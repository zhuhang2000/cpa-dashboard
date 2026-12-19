<template>
  <svg viewBox="0 0 360 250" fill="none" aria-hidden="true" :class="{ open }" stroke-linejoin="round">
    <defs>
      <linearGradient :id="id + 'velvet'" x2=".18" y2="1">
        <stop stop-color="#ff6950" />
        <stop offset=".4" stop-color="#e71b32" />
        <stop offset="1" stop-color="#9c0529" />
      </linearGradient>
      <linearGradient :id="id + 'foil'">
        <stop stop-color="#b55719" />
        <stop offset=".1" stop-color="#ffc656" />
        <stop offset=".28" stop-color="#fff6b0" />
        <stop offset=".58" stop-color="#ffbb42" />
        <stop offset=".89" stop-color="#df7719" />
        <stop offset="1" stop-color="#fff69a" />
      </linearGradient>
      <linearGradient :id="id + 'satin'" x2="0" y2="1">
        <stop stop-color="#fff3a5" />
        <stop offset=".18" stop-color="#ffd556" />
        <stop offset=".42" stop-color="#ffab20" />
        <stop offset=".65" stop-color="#ffea8d" />
        <stop offset="1" stop-color="#ac3909" />
      </linearGradient>
      <radialGradient :id="id + 'berry'" cx=".3" cy=".2" r=".8">
        <stop stop-color="#ffebca" />
        <stop offset=".3" stop-color="#ff5553" />
        <stop offset=".66" stop-color="#d61030" />
        <stop offset="1" stop-color="#770b29" />
      </radialGradient>
      <radialGradient :id="id + 'glow'">
        <stop stop-color="#ffffd7" />
        <stop offset=".3" stop-color="#ffe461" stop-opacity=".8" />
        <stop offset="1" stop-color="#ffac13" stop-opacity="0" />
      </radialGradient>
      <radialGradient :id="id + 'glass'" cx=".5" cy=".44" r=".56">
        <stop stop-color="#fff1ae" stop-opacity=".25" />
        <stop offset=".75" stop-color="#ffc44d" stop-opacity=".35" />
        <stop offset=".92" stop-color="#fffec9" stop-opacity=".82" />
        <stop offset="1" stop-color="#ec8f27" />
      </radialGradient>
      <linearGradient :id="id + 'beam'" x2="0" y2="1">
        <stop stop-color="#ffe89a" stop-opacity="0" />
        <stop offset="1" stop-color="#ffed7f" stop-opacity=".92" />
      </linearGradient>
      <path :id="id + 'star'" d="M0-10Q1-1 8 0Q1 1 0 10Q-1 1-8 0Q-1-1 0-10" fill="#fff8bc" />
      <g :id="id + 'flake'" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
        <path v-for="i in 6" :key="i" d="M0 0V-13M-3.6-10 0-7 3.6-10" :transform="`rotate(${i * 60})`" />
      </g>
      <pattern :id="id + 'paper'" width="32" height="32" patternUnits="userSpaceOnUse" patternTransform="rotate(9)">
        <use :href="'#' + id + 'flake'" transform="translate(8 8) scale(.52)" color="#ffe9a3" />
        <use :href="'#' + id + 'star'" transform="translate(24 24) scale(.45)" />
        <path d="M23 7h2M7 23h2" stroke="#ffefc2" stroke-width="2" />
      </pattern>
      <g :id="id + 'holly'">
        <path
          d="M0 0Q-4-12-13-13Q-12-23-23-26Q-18-35-27-47Q-12-40-6-45Q-6-33 6-34Q2-24 11-21Q1-15 0 0Z"
          fill="#107450"
          stroke="#65c481"
        />
        <path d="M0 0Q-4-12-13-13Q-12-23-23-26Q-18-35-27-47Q-6-22 0 0" fill="#024a38" />
        <path d="M0 0Q-6-22-24-43M-6-18l-11-7M-11-28l4-9" stroke="#adc95d" />
      </g>
      <g :id="id + 'sprig'">
        <use :href="'#' + id + 'holly'" transform="rotate(45)" />
        <use :href="'#' + id + 'holly'" transform="rotate(98) scale(.85)" />
        <use :href="'#' + id + 'holly'" transform="rotate(137) scale(.55)" />
        <g :fill="paint('berry')">
          <circle cx="0" cy="-6" r="7" />
          <circle cx="12" cy="-3" r="7" />
          <circle cx="4" cy="5" r="7" />
        </g>
      </g>
      <g :id="id + 'loop'" stroke="#ffda68" stroke-width=".8">
        <path d="M0 0C-40-60-62-44-62-19C-62 3-25 3 0 0Z" :fill="paint('satin')" />
        <path d="M-2 0C-23-22-52-33-58-20C-63-8-37 3-2 0Z" fill="#ae400b" />
        <path d="M-2 0Q-40-19-57-13Q-42 4-2 0" :fill="paint('satin')" />
        <path d="M-4-3Q-34-47-52-36" stroke="#fff7af" stroke-width="2" />
      </g>
    </defs>
    <!-- The front wall hides the prize until it clears the rim. -->
    <ellipse cx="176" cy="225" rx="110" ry="11" fill="#001c20" opacity=".42" class="shadow" />
    <path d="M104 143 163 128 256 139 201 161Z" fill="#942014" stroke="#ffda64" stroke-width="4" />
    <g v-if="open">
      <ellipse cx="180" cy="145" rx="105" ry="27" :fill="paint('glow')" />
      <g class="rays" :fill="paint('beam')">
        <path d="M135 151 44 29 101 13 181 151M188 153 242 5 314 19 222 149M145 151 126 2H229L214 151" />
        <path d="M148 151 19 68 31 62 168 151M205 151 319 61 330 65 217 150" />
      </g>
      <g class="pop">
        <g class="float">
          <circle cx="180" cy="81" r="99" :fill="paint('glow')" />
          <circle cx="180" cy="81" r="54" :fill="paint('glass')" stroke="#fffbc9" stroke-width="1.6" />
          <GiftArt v-if="art !== 'present'" :art="art" x="138" y="39" width="84" height="84" class="prize" />
          <g v-else class="prize" :fill="paint('satin')" stroke="#fffbc9" stroke-width="2">
            <path d="M180 37 193 65 224 69 201 91 207 121 180 106 153 121 159 91 136 69 167 65Z" />
            <path d="M180 37V82L136 69 167 65ZM180 82 207 121 201 91 224 69Z" fill="#fff3a1" stroke="none" />
            <circle v-if="golden" cx="180" cy="82" r="11" :fill="paint('berry')" />
          </g>
          <path
            d="M141 56Q149 42 167 37M135 68l1-3M211 116l6-7"
            stroke="white"
            opacity=".9"
            stroke-linecap="round"
            stroke-width="4"
          />
          <use :href="'#' + id + 'star'" x="223" y="48" />
          <use :href="'#' + id + 'star'" x="137" y="111" />
        </g>
      </g>
    </g>
    <path d="M104 143 201 158V232L104 214Z" :fill="paper" />
    <path d="M201 158 256 139V210L201 232Z" :fill="paper" />
    <path d="M201 158 256 139V210L201 232Z" fill="#450022" opacity=".4" />
    <path
      d="M104 143 201 158 256 139V210L201 232 104 214Z"
      :fill="paint('paper')"
      opacity=".48"
      :stroke="paint('foil')"
      stroke-width="2"
    />
    <path d="M105 210 201 227 255 206M201 158V231" stroke="#ffd775" opacity=".8" />
    <path d="M137 148 166 153V225L137 220ZM222 151 239 145V217L222 224Z" :fill="ribbon" stroke="#ffda69" />
    <path d="M141 150V220M162 153V224M226 150V222M236 148V218" stroke="#fff3b2" />
    <path d="M104 143 201 158 256 139" stroke="#ffdb65" stroke-width="5" />
    <path d="M104 142 201 157 256 138" stroke="#fffee8" stroke-width="2" />
    <g transform="translate(152 186) skewY(10) scale(1 1.04)">
      <circle cy="2" r="20" fill="#8b3012" />
      <circle r="20" :fill="paint('foil')" />
      <circle r="16" :fill="paint('velvet')" stroke="#fff7ad" />
      <use :href="'#' + id + 'flake'" color="#fff4b2" />
    </g>
    <use :href="'#' + id + 'sprig'" transform="translate(247 203) rotate(20) scale(.92)" />
    <use :href="'#' + id + 'sprig'" transform="translate(259 207) rotate(60) scale(.55)" />
    <g class="lid">
      <path d="M97 121 162 105 263 118 202 139Z" :fill="paper" stroke="#ffd675" stroke-width="2" />
      <path d="M97 121 202 139 263 118V147L202 169 97 151Z" :fill="paper" stroke="#ffda68" stroke-width="2" />
      <path d="M202 139 263 118V147L202 169Z" fill="#630024" opacity=".35" />
      <path d="M98 127 202 144 262 123M98 146 202 164 262 142" stroke="#ffdc77" stroke-width="2" />
      <path
        d="M135 157V127L195 109 224 113 168 133V162ZM220 162V133L119 116 141 110 242 125V154Z"
        :fill="ribbon"
        stroke="#ffe590"
      />
      <g transform="translate(180 119) rotate(-4)">
        <path
          d="M0 0Q-20 54-57 53L-45 37-60 32Q-28 30-7-3M1 0Q34 32 58 21L49 36 60 43Q18 53 1 0"
          :fill="paint('satin')"
          stroke="#ffe887"
        />
        <use :href="'#' + id + 'loop'" />
        <use :href="'#' + id + 'loop'" transform="scale(-1 1)" />
        <rect x="-12" y="-16" width="24" height="25" rx="8" :fill="paint('foil')" stroke="#ffea8d" />
        <use :href="'#' + id + 'sprig'" transform="translate(2 1) rotate(-28) scale(.5)" />
      </g>
    </g>
    <g v-if="open">
      <use
        v-for="([x, y, size], i) in stars"
        :key="i"
        :href="'#' + id + 'star'"
        :transform="`translate(${x} ${y}) scale(${size})`"
        class="spark"
        :style="{ animationDelay: `${-0.37 * i}s` }"
      />
    </g>
  </svg>
</template>
<script setup>
import { computed, useId } from 'vue'
import GiftArt from './GiftArt.vue'
const props = defineProps({ art: String, golden: Boolean, open: Boolean })
const id = useId()
const paint = (name) => `url(#${id}${name})`
const paper = computed(() => paint(props.golden ? 'satin' : 'velvet'))
const ribbon = computed(() => paint(props.golden ? 'velvet' : 'foil'))
const stars = [
  [48, 115, 0.7],
  [88, 85, 1],
  [105, 108, 0.45],
  [128, 30, 0.6],
  [251, 84, 0.55],
  [282, 98, 1.12],
  [303, 148, 0.6],
  [257, 138, 0.8],
  [205, 218, 0.55],
  [110, 167, 0.65],
  [146, 138, 0.42],
]
</script>
<style scoped>
.shadow {
  filter: blur(5px);
}
.prize {
  filter: drop-shadow(0 4px 3px #842a0959);
}
.rays {
  opacity: 0.46;
}
.pop,
.lid {
  transform-origin: 180px 146px;
}
.open .lid {
  transform: translate(-98px, 32px) rotate(-62deg) scale(0.67);
  filter: drop-shadow(2px 5px 3px #34051955);
}
.spark {
  filter: drop-shadow(0 0 3px #ffcb39);
}
@media (prefers-reduced-motion: no-preference) {
  .open .lid {
    animation: toss 0.83s both;
  }
  .rays {
    animation: flash 0.85s ease-out both;
  }
  .pop {
    animation: spring 0.72s 0.13s both;
  }
  .float {
    animation: float 3s 1s ease-in-out infinite;
  }
  .spark {
    animation: twinkle 2.3s ease-in-out infinite;
  }
  @keyframes toss {
    0% {
      transform: none;
      animation-timing-function: ease-out;
    }
    38% {
      transform: translate(-70px, -102px) rotate(-30deg) scale(0.92);
      animation-timing-function: ease-in;
    }
    81% {
      transform: translate(-98px, 39px) rotate(-69deg) scale(0.67);
    }
  }
  @keyframes flash {
    0% {
      opacity: 0;
    }
    25% {
      opacity: 1;
    }
  }
  @keyframes spring {
    0% {
      transform: translateY(20px) scale(0.05);
      opacity: 0;
    }
    24% {
      opacity: 1;
    }
    60% {
      transform: translateY(-7px) scale(1.06);
    }
  }
  @keyframes float {
    50% {
      transform: translateY(-5px);
    }
  }
  @keyframes twinkle {
    50% {
      opacity: 0.24;
    }
  }
}
</style>
