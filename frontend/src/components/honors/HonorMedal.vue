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
      <template v-if="kind === 'globe'">
        <clipPath :id="uid + 'globe'">
          <circle cx="60" cy="52" r="35" />
        </clipPath>
        <radialGradient :id="uid + 'sky'" cx=".48" cy=".85" r=".87">
          <stop stop-color="#8fbfa3" />
          <stop offset=".58" stop-color="#286757" />
          <stop offset="1" stop-color="#092f29" />
        </radialGradient>
        <radialGradient :id="uid + 'snow'" cx=".36" cy=".28" r=".77">
          <stop stop-color="#fffef4" />
          <stop offset=".6" stop-color="#fff8df" />
          <stop offset="1" stop-color="#bbcfbb" />
        </radialGradient>
        <linearGradient :id="uid + 'scarlet'" x2=".34" y2="1">
          <stop stop-color="#ff9064" />
          <stop offset=".45" stop-color="#dc4232" />
          <stop offset="1" stop-color="#932122" />
        </linearGradient>
        <g :id="uid + 'antler'">
          <path
            d="M48 42C42 38 37 33 33 28Q18 28 13 15Q12 11 16 14Q24 22 30 21Q26 12 30 4Q32 1 33 6Q33 17 37 21Q41 19 42 12Q43 9 45 12Q47 21 40 26Q44 32 53 35Z"
            :fill="gold"
            stroke="#804315"
            stroke-width="1.5"
          />
          <path d="M15 15Q22 24 33 23M31 6Q30 27 48 37M38 24Q43 21 43 14" stroke="#fff4ae" stroke-width="1.6" />
        </g>
      </template>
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
    <g v-if="kind === 'globe'">
      <circle cx="60" cy="52" r="35" :fill="sky" />
      <path d="M49 25h.1M31 47h.1M89 46h.1M86 64h.1M71 24h.1M82 58h.1" stroke="#fff4d0" stroke-width="2.3" />
      <use :href="'#' + uid + 'glint'" transform="translate(38 41) scale(.62)" />
      <use :href="'#' + uid + 'glint'" transform="translate(86 52) scale(.55)" />
      <use :href="'#' + uid + 'antler'" />
      <use :href="'#' + uid + 'antler'" transform="translate(120) scale(-1 1)" />

      <g :clip-path="`url(#${uid}globe)`">
        <path d="M37 47 31 58H34L28 67H46L40 58H43Z" fill="#0a4435" stroke="#f6dfa8" />
        <path d="M31 58 37 47 43 58 37 55Z" fill="#fff6d9" />
        <path d="M25 69Q38 63 54 69T95 65V89H25Z" fill="#b2cbb7" stroke="#fff8dd" />
        <ellipse cx="60" cy="76" rx="19" ry="17" :fill="snow" stroke="#fffde3" />
      </g>
      <ellipse cx="60" cy="49" rx="17" ry="14" :fill="snow" stroke="#fffde3" />
      <path d="M53 48v.7M67 48v.7" stroke="#35291e" stroke-width="4.2" />
      <path d="M52.5 47.6h.1M66.5 47.6h.1" stroke="#fff" stroke-width="1.4" />
      <path d="M49 52h2M69 52h2" stroke="#f7ad88" stroke-width="3.3" />
      <path d="M56 55q4 4 9-1" stroke="#703331" stroke-width="1.7" />
      <path d="M53 51 60 49Q64 51 60 53Z" fill="#ff8a16" stroke="#e56610" />

      <g :fill="scarlet" stroke="#ffe6a0" stroke-width="1.1">
        <path d="M45 40Q51 22 61 22Q71 22 80 40L71 36V42Z" />
        <path d="M70 62Q78 62 81 72L74 77Q72 70 65 66Z" />
        <path d="M45 57Q60 63 75 57Q80 59 76 64Q60 72 44 64Q40 59 45 57Z" />
      </g>
      <path d="M72 36 68 31" stroke="#942325" stroke-width="1.5" />
      <path d="M50 35Q54 27 59 26M73 72 78 69" stroke="#ffcf8d" stroke-width="1.5" />
      <g :fill="snow" stroke="#fffde3">
        <path d="M43 38Q58 31 76 38Q79 42 75 44Q60 37 44 44Q40 43 43 38Z" />
        <circle cx="80" cy="41" r="4.5" />
      </g>

      <!-- The star clasp echoes the cut of the gems on the rim. -->
      <path d="M48 62Q60 72 72 62" stroke="#ffdf86" stroke-width="1.8" />
      <path
        d="M60 61 63 67 70 68 65 73 66 80 60 77 54 80 55 73 50 68 57 67Z"
        :fill="gold"
        stroke="#a45c19"
        stroke-width="1.3"
      />
      <path d="M60 62V71L51 68 57 68ZM60 71 69 68 64 73 65 79ZM60 71V76L55 79Z" fill="#fff5a7" />
      <path d="M60 67 63.5 71 60 75 56.5 71Z" :fill="jade" stroke="#915213" />
      <g transform="translate(66 68)">
        <use :href="'#' + uid + 'glint'" class="star-glint" />
      </g>
    </g>
    <g v-else :fill="gold" stroke="#fff4ae" stroke-width="1.4">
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
    <use :href="'#' + uid + 'glint'" :x="kind === 'globe' ? 21 : 29" :y="kind === 'globe' ? 32 : 21" />
    <use :href="'#' + uid + 'glint'" transform="translate(89 76) scale(.75)" />
  </svg>
</template>
<script setup>
import { computed, useId } from 'vue'
const props = defineProps({ kind: { type: String, required: true } })
const colors = computed(
  () =>
    ({
      globe: ['#468b69', '#15513b', '#092d24'],
      tree: ['#138671', '#035143', '#022e30'],
      star: ['#43adff', '#2055b6', '#101b6a'],
      lantern: ['#ff9840', '#e54b23', '#701622'],
      anniversary: ['#c18aff', '#7845c0', '#3b1c6c'],
    })[props.kind],
)
const uid = useId()
const [rim, gold, core, ruby, jade, sky, snow, scarlet] = [
  'rim',
  'gold',
  'core',
  'ruby',
  'jade',
  'sky',
  'snow',
  'scarlet',
].map((key) => `url(#${uid}${key})`)
</script>

<style scoped>
.star-glint {
  opacity: 0;
}
@media (prefers-reduced-motion: no-preference) {
  .medal .star-glint {
    animation: sparkle 0.9s 0.35s ease-in-out;
  }
}
@keyframes sparkle {
  0% {
    transform: scale(0.2) rotate(-30deg);
  }
  45% {
    transform: scale(1.45);
    opacity: 1;
  }
  100% {
    transform: scale(0.2) rotate(30deg);
  }
}
</style>
