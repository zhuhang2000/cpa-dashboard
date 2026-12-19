import { discount, money } from '@/utils/format'

export function giftDate(iso) {
  const [, month, day] = iso.split('-')
  return `${Number(month)} 月 ${Number(day)} 日`
}

export function discountText(rate) {
  const value = rate * 10
  return Number.isInteger(value) && value > 0 && value < 10 ? `${'一二三四五六七八九'[value - 1]}折` : discount(rate)
}

export function rewardLabel(gift) {
  const { type, rate } = gift.reward
  if (type === 'model_discount') return `模型 ${discount(rate)}`
  if (type === 'recharge_match') return '查看充值券'
  return money(gift.amount)
}

export function rewardDetails(gift, endsOn) {
  const { type, rate, limit } = gift.reward
  const end = giftDate(endsOn)
  if (type === 'model_discount') {
    return {
      headline: `全模型 ${discount(rate)}`,
      wish: `领取即生效，至 ${end}结束。按官方价${discountText(rate)}计费。`,
    }
  }
  if (type === 'recharge_match') {
    return {
      headline: '充多少送多少',
      wish: `你已获得充值优惠券，最高赠送 ${money(limit)}。可在 ${end}结束前联系管理员充值。`,
    }
  }
  return { wish: gift.wish }
}
