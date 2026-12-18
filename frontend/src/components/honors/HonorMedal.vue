<template>
  <svg viewBox="0 0 120 120" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <defs>
      <linearGradient :id="uid + 'rim'" x1=".15" y1="0" x2=".85" y2="1">
        <stop stop-color="#af5d1c" />
        <stop offset=".15" stop-color="#fff2ae" />
        <stop offset=".28" stop-color="#ffce68" />
        <stop offset=".46" stop-color="#ab4b0d" />
        <stop offset=".62" stop-color="#ffcd66" />
        <stop offset=".75" stop-color="#fff8c6" />
        <stop offset="1" stop-color="#ad511b" />
      </linearGradient>
      <linearGradient :id="uid + 'gold'" x2=".22" y2="1">
        <stop stop-color="#fff9c1" />
        <stop offset=".29" stop-color="#ffdc68" />
        <stop offset=".66" stop-color="#ee8c20" />
        <stop offset=".9" stop-color="#ffdb75" />
        <stop offset="1" stop-color="#cd701c" />
      </linearGradient>
      <radialGradient :id="uid + 'core'" cx=".46" cy=".35" r=".65">
        <stop :stop-color="colors[0]" />
        <stop offset=".68" :stop-color="colors[1]" />
        <stop offset="1" :stop-color="colors[2]" />
      </radialGradient>
      <linearGradient :id="uid + 'jade'" x2=".25" y2="1">
        <stop stop-color="#a1ffc7" />
        <stop offset=".52" stop-color="#26bd83" />
        <stop offset="1" stop-color="#02715c" />
      </linearGradient>
      <radialGradient :id="uid + 'ruby'" cx=".32" cy=".19" r=".8">
        <stop stop-color="#fff6e6" />
        <stop offset=".32" stop-color="#ff6960" />
        <stop offset=".7" stop-color="#ee1240" />
        <stop offset="1" stop-color="#94062e" />
      </radialGradient>
      <path :id="uid + 'glint'" d="M0-8Q1-1 7 0Q1 1 0 8Q-1 1-7 0Q-1-1 0-8" fill="#fffad7" />
      <g :id="uid + 'edge'">
        <path d="M56 90 43 115 36 105 22 108 36 78Z" :fill="core" stroke="#974710" stroke-width="1.5" />
        <path d="M26 106 40 81M40 110 52 87" stroke="#ffe194" stroke-width="2" />
        <path d="M36 78 30 93 48 105 56 90" fill="#350612" opacity=".36" />
        <path d="M41 91Q13 81 12 46" :stroke="gold" stroke-width="2" />
        <path
          d="M16 64Q-1 58 3 40Q16 49 16 64ZM22 76Q4 74 3 59Q19 64 22 76ZM32 87Q14 89 10 75Q28 78 32 87ZM44 93Q32 102 21 90Q34 87 44 93Z"
          :fill="rim"
          stroke="#b5732d"
          stroke-width=".7"
        />
      </g>
    </defs>
    <use :href="'#' + uid + 'edge'" />
    <use :href="'#' + uid + 'edge'" transform="translate(120) scale(-1 1)" />
    <circle cx="60" cy="54" r="44" fill="#914515" />
    <circle cx="60" cy="52" r="44" :fill="rim" stroke="#cb8032" />
    <circle cx="60" cy="52" r="40.5" :fill="core" stroke="#ffefaa" />
    <circle cx="60" cy="52" r="38.5" stroke="#ffe49b" stroke-width="1.8" stroke-dasharray=".1 4.2" />
    <circle cx="60" cy="52" r="36" :stroke="rim" stroke-width="2" />
    <g :fill="gold" stroke="#fff4ae" stroke-width="1.4">
      <path
        d="M60 17V87M25 52H95M35 27 85 77M35 77 85 27M28 39 92 65M28 65 92 39M47 20 73 84M47 84 73 20"
        stroke="white"
        stroke-width="3"
        opacity=".08"
      />
      <g v-if="kind === 'tree'">
        <path d="M56 64h8v14h-8Z" />
        <g :fill="jade" stroke-width="2">
          <path d="M60 40 34 69Q60 78 86 69Z" />
          <path d="M60 32 39 56Q60 65 81 56Z" />
          <path d="M60 26 44 44Q60 51 76 44Z" />
        </g>
        <path d="M60 18 63 24 70 25 65 30 66 37 60 33 54 37 55 30 50 25 57 24Z" />
        <g :fill="ruby">
          <circle cx="51" cy="51" r="3.1" />
          <circle cx="65" cy="44" r="3.1" />
          <circle cx="70" cy="64" r="3.1" />
          <circle cx="53" cy="68" r="3.1" />
        </g>
      </g>
      <g v-else-if="kind === 'star'">
        <path d="M60 21 69 42 92 45 75 60 80 82 60 70 40 82 45 60 28 45 51 42Z" />
        <path d="M60 21V54L28 45 51 42ZM60 54 92 45 75 60 80 82ZM60 54V70L40 82Z" fill="#fff9bd" stroke="none" />
        <path d="M60 43 68 53 60 64 52 53Z" :fill="core" />
      </g>
      <g v-else-if="kind === 'lantern'">
        <path d="M52 31Q60 12 68 31M60 66V81M56 68V77M64 68V77" stroke-width="3" />
        <ellipse cx="60" cy="49" rx="25" ry="19" :fill="ruby" />
        <ellipse cx="60" cy="49" rx="15" ry="19" fill="none" />
        <path d="M60 39 68 49 60 59 52 49Z" />
        <rect x="47" y="27" width="26" height="6" rx="3" />
        <rect x="47" y="65" width="26" height="6" rx="3" />
      </g>
      <g v-else>
        <path d="M46 40 60 29H68V66H77V75H43V66H55V44L46 50Z" />
        <use :href="'#' + uid + 'glint'" x="78" y="37" />
      </g>
    </g>
    <path d="M50 10 60 2 70 10 60 18ZM50 94 60 86 70 94 60 102Z" :fill="rim" stroke="#da903e" />
    <path d="M55 10 60 6 65 10 60 14ZM55 94 60 90 65 94 60 98Z" :fill="core" />
    <use :href="'#' + uid + 'glint'" x="29" y="21" />
    <use :href="'#' + uid + 'glint'" transform="translate(89 76) scale(.75)" />
  </svg>
</template>
<script setup>
import { computed, useId } from 'vue'
const props = defineProps({ kind: { type: String, required: true } })
const colors = computed(
  () =>
    ({
      tree: ['#138671', '#035143', '#022e30'],
      star: ['#43adff', '#2055b6', '#101b6a'],
      lantern: ['#ff9840', '#e54b23', '#701622'],
      anniversary: ['#c18aff', '#7845c0', '#3b1c6c'],
    })[props.kind],
)
const uid = useId()
const [rim, gold, core, ruby, jade] = ['rim', 'gold', 'core', 'ruby', 'jade'].map((key) => `url(#${uid}${key})`)
</script>
