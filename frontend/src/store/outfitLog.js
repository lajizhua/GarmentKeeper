/**
 * Outfit Log Store - 今日穿搭打卡记录（localStorage 持久化）
 */
import { defineStore } from 'pinia'

const STORAGE_KEY = 'garment_keeper_outfit_log'

function loadLog() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || []
  } catch {
    return []
  }
}

function saveLog(log) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(log))
}

function getDateKey(date = new Date()) {
  return date.toISOString().slice(0, 10) // 'YYYY-MM-DD'
}

export const useOutfitLogStore = defineStore('outfitLog', {
  state: () => ({
    logs: loadLog()
  }),

  getters: {
    /**
     * 今天的穿搭记录
     */
    todayLog: (state) => {
      const today = getDateKey()
      return state.logs.find(l => l.date === today) || null
    },

    /**
     * 最近 N 天穿过的衣物 ID 列表（用于推荐时去重）
     */
    recentWornIds: (state) => {
      const cutoff = new Date()
      cutoff.setDate(cutoff.getDate() - 7)
      const cutoffStr = getDateKey(cutoff)

      const ids = new Set()
      state.logs
        .filter(l => l.date >= cutoffStr)
        .forEach(l => l.garmentIds.forEach(id => ids.add(id)))
      return [...ids]
    },

    /**
     * 获取最近的日志（最新在前）
     */
    recentLogs: (state) => {
      return [...state.logs].sort((a, b) => b.date.localeCompare(a.date)).slice(0, 30)
    }
  },

  actions: {
    /**
     * 记录今日穿搭
     * @param {number[]} garmentIds - 今天穿的衣物 ID 列表
     * @param {Object[]} garments - 衣物详情（用于展示）
     */
    logToday(garmentIds, garments) {
      const today = getDateKey()
      const existing = this.logs.findIndex(l => l.date === today)

      const entry = {
        date: today,
        garmentIds,
        garments: garments.map(g => ({
          id: g.id,
          name: g.name,
          category: g.category,
          image_path: g.image_path
        })),
        createdAt: new Date().toISOString()
      }

      if (existing !== -1) {
        this.logs[existing] = entry
      } else {
        this.logs.push(entry)
      }

      // 只保留最近 90 天
      const cutoff = new Date()
      cutoff.setDate(cutoff.getDate() - 90)
      const cutoffStr = getDateKey(cutoff)
      this.logs = this.logs.filter(l => l.date >= cutoffStr)

      saveLog(this.logs)
    },

    /**
     * 删除某天的记录
     */
    deleteLog(date) {
      this.logs = this.logs.filter(l => l.date !== date)
      saveLog(this.logs)
    }
  }
})
