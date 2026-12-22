import { discount, money } from '@/utils/format'

export function giftDate(iso) {
  const [, month, day] = iso.split('-')
  return `${Number(month)} 月 ${Number(day)} 日`
}

function discountText(rate) {
  const value = rate * 10
  return Number.isInteger(value) && value > 0 && value < 10 ? `${'一二三四五六七八九'[value - 1]}折` : discount(rate)
}

export function rewardDetails(gift, endsOn) {
  const { type, rate, limit, percent, expires_on } = gift.reward
  if (type === 'model_discount') {
    return {
      headline: `全模型 ${discount(rate)}`,
      wish: `领取即生效，至 ${giftDate(endsOn)}结束。按官方价${discountText(rate)}计费。`,
    }
  }
  if (type === 'recharge_match') {
    return {
      headline: percent === 100 ? '圣诞双倍礼遇' : `充值加赠 ${percent}%`,
      wish: `充值享 ${percent}% 加赠，最高赠送 ${money(limit)}。可在 ${giftDate(expires_on)}结束前联系管理员充值。`,
    }
  }
  if (type === 'special_invite') {
    return { headline: '圣诞邀请码', invite: gift.reward, expiresOn: giftDate(endsOn) }
  }
  return {}
}
