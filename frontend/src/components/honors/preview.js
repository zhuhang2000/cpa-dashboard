import { shallowRef } from 'vue'

// Preview data only. Refreshing the page restores the original combination.
export const honors = [
  {
    id: 'globe',
    name: '圣诞雪境',
    title: '圣诞奇迹',
    rarity: '传说',
    rule: '在 2026 年圣诞盲盒中抽中最高奖，全站仅 1 枚。',
    earned: '2026.12.25',
  },
  {
    id: 'tree',
    name: '圣诞之树',
    title: '圣诞同行者',
    rarity: '史诗',
    rule: '在 2026 年 12 月 19 日至 25 日，集齐七份圣诞礼物。',
    earned: '2026.12.25',
  },
  {
    id: 'star',
    name: '创始之星',
    title: '创始用户',
    rarity: '绝版',
    rule: '在平台创立初期加入，成为首批用户。',
    earned: '2026.12.01',
  },
  { id: 'lantern', name: '新春灯笼', title: '新春福星', rarity: '限定', rule: '参与新春限定活动后获得。' },
  { id: 'anniversary', name: '周年纪念', title: '一路相伴', rarity: '稀有', rule: '账号注册满一周年后获得。' },
]
export const wornBadge = shallowRef(honors[0])
export const wornTitle = shallowRef(honors[0])
