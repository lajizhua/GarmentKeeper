/**
 * Outfit Store - 收藏套装管理（localStorage 持久化）
 */
import { defineStore } from 'pinia'

const STORAGE_KEY = 'garment_keeper_outfits'

function loadOutfits() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || []
  } catch {
    return []
  }
}

function saveOutfits(outfits) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(outfits))
}

export const useOutfitStore = defineStore('outfit', {
  state: () => ({
    savedOutfits: loadOutfits()
  }),

  getters: {
    outfitCount: (state) => state.savedOutfits.length
  },

  actions: {
    /**
     * 收藏一组推荐为套装
     * @param {Object} outfit - { style, occasion, items: [...], tips, weather_summary }
     */
    saveOutfit(outfit) {
      const entry = {
        id: Date.now(),
        ...outfit,
        savedAt: new Date().toISOString()
      }
      this.savedOutfits.unshift(entry)
      saveOutfits(this.savedOutfits)
      return entry
    },

    deleteOutfit(outfitId) {
      this.savedOutfits = this.savedOutfits.filter(o => o.id !== outfitId)
      saveOutfits(this.savedOutfits)
    }
  }
})
