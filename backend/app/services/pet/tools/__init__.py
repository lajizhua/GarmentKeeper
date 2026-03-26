import importlib
import pkgutil
import logging

logger = logging.getLogger(__name__)

_loaded = False


def load_all_tools():
    global _loaded
    if _loaded:
        return
    _loaded = True

    package_path = __path__
    for _, module_name, _ in pkgutil.iter_modules(package_path):
        if module_name.startswith('_'):
            continue
        try:
            importlib.import_module(f"{__name__}.{module_name}")
            logger.info(f"Loaded tool module: {module_name}")
        except Exception as e:
            logger.error(f"Failed to load tool module {module_name}: {e}")
