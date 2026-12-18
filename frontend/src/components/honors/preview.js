import { shallowRef } from 'vue'

export const preview = import.meta.env.MODE === 'christmas-preview'
const tree = {
  id: 'tree',
  name: '圣诞之树',
  title: '圣诞同行者',
  rarity: '永久限定',
  rule: '2026 年 12 月 19 日至 25 日集齐七份圣诞礼物后自动获得。',
  earned: '2026.12.25',
}

// Only the preview lets users try on other medals and titles.
export const honors = preview
  ? [
      tree,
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
  : [tree]
export const wornBadge = shallowRef(tree)
export const wornTitle = shallowRef(preview ? tree : null)
