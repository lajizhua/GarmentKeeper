from datetime import datetime
import os
from flask import Blueprint, request, jsonify, send_from_directory, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models import db
from app.models.garment import Garment
from app.utils import save_image, delete_image, allowed_file, analyze_garment_image
from app.services.cache_service import CacheService
from app.services.rag_service import RAGService

garment_bp = Blueprint('garment', __name__)

@garment_bp.route('', methods=['GET'])
@jwt_required()
def list_garments():
    user_id = int(get_jwt_identity())
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    category = request.args.get('category')
    season = request.args.get('season')
    keyword = request.args.get('keyword')

    query = Garment.query.filter_by(user_id=user_id)

    if category:
        query = query.filter_by(category=category)
    if season:
        query = query.filter_by(season=season)
    if keyword:
        query = query.filter(
            (Garment.name.like(f'%{keyword}%')) |
            (Garment.brand.like(f'%{keyword}%')) |
            (Garment.notes.like(f'%{keyword}%'))
        )

    pagination = query.order_by(Garment.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'garments': [g.to_dict() for g in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200

@garment_bp.route('', methods=['POST'])
@jwt_required()
def create_garment():
    user_id = int(get_jwt_identity())

    # 检查是否使用已分析的图片
    existing_filename = request.form.get('image_filename')

    if existing_filename:
        # 使用AI分析后已保存的图片
        image_path = os.path.join(current_app.config['UPLOAD_FOLDER'], existing_filename)
        if not os.path.exists(image_path):
            return jsonify({'error': '图片不存在，请重新上传'}), 400
        unique_filename = existing_filename
    else:
        # 新上传图片
        if 'image' not in request.files:
            return jsonify({'error': '请上传图片'}), 400

        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': '请选择图片文件'}), 400

        if not allowed_file(file.filename):
            return jsonify({'error': '不支持的图片格式，请上传 JPG、PNG、GIF 或 WEBP 格式'}), 400

        unique_filename, original_filename = save_image(file)
        if not unique_filename:
            return jsonify({'error': '图片保存失败'}), 500

    purchase_date = None
    purchase_date_str = request.form.get('purchase_date')
    if purchase_date_str:
        try:
            purchase_date = datetime.strptime(purchase_date_str, '%Y-%m-%d').date()
        except ValueError:
            pass

    garment = Garment(
        user_id=user_id,
        name=request.form.get('name'),
        brand=request.form.get('brand'),
        size=request.form.get('size'),
        season=request.form.get('season'),
        category=request.form.get('category'),
        color=request.form.get('color'),
        style=request.form.get('style'),
        material=request.form.get('material'),
        features=request.form.get('features'),
        purchase_date=purchase_date,
        notes=request.form.get('notes'),
        image_path=f'/api/garments/image/{unique_filename}',
        image_filename=unique_filename
    )

    db.session.add(garment)
    db.session.commit()
    CacheService.invalidate_garments(user_id)
    RAGService.index_garment(garment.to_dict(), user_id)

    return jsonify({
        'message': '服饰添加成功',
        'garment': garment.to_dict()
    }), 201

@garment_bp.route('/<int:garment_id>', methods=['GET'])
@jwt_required()
def get_garment(garment_id):
    user_id = int(get_jwt_identity())
    garment = Garment.query.filter_by(id=garment_id, user_id=user_id).first()

    if not garment:
        return jsonify({'error': '服饰不存在'}), 404

    return jsonify({'garment': garment.to_dict()}), 200

@garment_bp.route('/<int:garment_id>', methods=['PUT'])
@jwt_required()
def update_garment(garment_id):
    user_id = int(get_jwt_identity())
    garment = Garment.query.filter_by(id=garment_id, user_id=user_id).first()

    if not garment:
        return jsonify({'error': '服饰不存在'}), 404

    data = request.get_json()

    if 'name' in data:
        garment.name = data['name']
    if 'brand' in data:
        garment.brand = data['brand']
    if 'size' in data:
        garment.size = data['size']
    if 'season' in data:
        garment.season = data['season']
    if 'category' in data:
        garment.category = data['category']
    if 'notes' in data:
        garment.notes = data['notes']
    if 'color' in data:
        garment.color = data['color']
    if 'style' in data:
        garment.style = data['style']
    if 'material' in data:
        garment.material = data['material']
    if 'features' in data:
        garment.features = data['features']
    if 'purchase_date' in data:
        if data['purchase_date']:
            try:
                garment.purchase_date = datetime.strptime(data['purchase_date'], '%Y-%m-%d').date()
            except ValueError:
                pass
        else:
            garment.purchase_date = None

    db.session.commit()
    CacheService.invalidate_garments(user_id)

    return jsonify({
        'message': '服饰信息更新成功',
        'garment': garment.to_dict()
    }), 200

@garment_bp.route('/<int:garment_id>', methods=['DELETE'])
@jwt_required()
def delete_garment(garment_id):
    user_id = int(get_jwt_identity())
    garment = Garment.query.filter_by(id=garment_id, user_id=user_id).first()

    if not garment:
        return jsonify({'error': '服饰不存在'}), 404

    delete_image(garment.image_filename)
    db.session.delete(garment)
    db.session.commit()
    CacheService.invalidate_garments(user_id)
    RAGService.remove_garment(garment_id)

    return jsonify({'message': '服饰删除成功'}), 200

@garment_bp.route('/batch', methods=['DELETE'])
@jwt_required()
def batch_delete_garments():
    user_id = int(get_jwt_identity())
    data = request.get_json()
    ids = data.get('ids', [])

    if not ids:
        return jsonify({'error': '请选择要删除的服饰'}), 400

    garments = Garment.query.filter(
        Garment.id.in_(ids),
        Garment.user_id == user_id
    ).all()

    for garment in garments:
        delete_image(garment.image_filename)
        db.session.delete(garment)

    db.session.commit()
    CacheService.invalidate_garments(user_id)

    return jsonify({
        'message': f'成功删除 {len(garments)} 件服饰'
    }), 200

@garment_bp.route('/image/<filename>', methods=['GET'])
def get_image(filename):
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)

@garment_bp.route('/categories', methods=['GET'])
@jwt_required()
def get_categories():
    user_id = int(get_jwt_identity())
    categories = db.session.query(Garment.category).filter(
        Garment.user_id == user_id,
        Garment.category.isnot(None)
    ).distinct().all()

    return jsonify({
        'categories': [c[0] for c in categories if c[0]]
    }), 200

@garment_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    user_id = int(get_jwt_identity())

    total = Garment.query.filter_by(user_id=user_id).count()

    by_category = db.session.query(
        Garment.category,
        db.func.count(Garment.id)
    ).filter(
        Garment.user_id == user_id
    ).group_by(Garment.category).all()

    by_season = db.session.query(
        Garment.season,
        db.func.count(Garment.id)
    ).filter(
        Garment.user_id == user_id
    ).group_by(Garment.season).all()

    return jsonify({
        'total': total,
        'by_category': {c or '未分类': count for c, count in by_category},
        'by_season': {s or '未设置': count for s, count in by_season}
    }), 200


@garment_bp.route('/analyze', methods=['POST'])
@jwt_required()
def analyze_image():
    """AI智能分析服饰图片"""
    if 'image' not in request.files:
        return jsonify({'error': '请上传图片'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': '请选择图片文件'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': '不支持的图片格式'}), 400

    # 检查AI是否启用
    if not current_app.config.get('AI_ENABLED'):
        return jsonify({'error': 'AI分析功能未启用', 'ai_enabled': False}), 400

    # 临时保存图片进行分析
    unique_filename, original_filename = save_image(file)
    if not unique_filename:
        return jsonify({'error': '图片保存失败'}), 500

    image_path = os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename)

    try:
        # 调用AI分析
        analysis = analyze_garment_image(image_path, original_filename)

        if 'error' in analysis:
            # 分析失败，删除临时图片
            delete_image(unique_filename)
            return jsonify({
                'error': analysis['error'],
                'ai_enabled': True
            }), 400

        # 返回分析结果和图片信息
        return jsonify({
            'analysis': analysis,
            'image_filename': unique_filename,
            'image_path': f'/api/garments/image/{unique_filename}',
            'ai_enabled': True
        }), 200

    except Exception as e:
        # 发生异常，删除临时图片
        delete_image(unique_filename)
        return jsonify({'error': f'分析失败: {str(e)}'}), 500


@garment_bp.route('/ai-status', methods=['GET'])
@jwt_required()
def get_ai_status():
    return jsonify({
        'ai_enabled': current_app.config.get('AI_ENABLED', False),
        'ai_model': current_app.config.get('AI_MODEL', '')
    }), 200


@garment_bp.route('/<int:garment_id>/analyze', methods=['POST'])
@jwt_required()
def analyze_existing_garment(garment_id):
    user_id = int(get_jwt_identity())
    garment = Garment.query.filter_by(id=garment_id, user_id=user_id).first()

    if not garment:
        return jsonify({'error': '服饰不存在'}), 404

    if not current_app.config.get('AI_ENABLED'):
        return jsonify({'error': 'AI分析功能未启用', 'ai_enabled': False}), 400

    image_path = os.path.join(
        current_app.config['UPLOAD_FOLDER'],
        garment.image_filename
    )

    if not os.path.exists(image_path):
        return jsonify({'error': '图片文件不存在'}), 404

    try:
        analysis = analyze_garment_image(image_path, garment.image_filename)

        if 'error' in analysis:
            return jsonify({'error': analysis['error'], 'ai_enabled': True}), 400

        garment.apply_ai_analysis(analysis)
        db.session.commit()
        CacheService.invalidate_garments(user_id)

        return jsonify({
            'analysis': analysis,
            'garment': garment.to_dict()
        }), 200

    except Exception as e:
        return jsonify({'error': f'分析失败: {str(e)}'}), 500
