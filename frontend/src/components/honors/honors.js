import { computed } from 'vue'
import { sessionStore } from '@/stores'

export const honors = [
  {
    id: 'tree',
    name: '圣诞之树',
    title: '圣诞同行者',
    rarity: '限定',
    rule: '2026 年 12 月 19 日至 25 日集齐七份圣诞礼物后自动获得。',
  },
  { id: 'star', name: '创始之星', title: '创始用户', rarity: '绝版' },
  { id: 'lantern', name: '新春灯笼', title: '新春福星', rarity: '限定' },
  { id: 'anniversary', name: '周年纪念', title: '一路相伴', rarity: '稀有' },
]

export function honorById(id) {
  return honors.find((item) => item.id === id)
}

export const wornBadge = computed(() => honorById(sessionStore.user?.equipped_badge))
export const wornTitle = computed(() => honorById(sessionStore.user?.equipped_title))
