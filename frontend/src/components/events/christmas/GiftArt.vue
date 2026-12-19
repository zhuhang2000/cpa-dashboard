<template>
  <svg viewBox="0 0 80 80" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <defs>
      <linearGradient :id="uid + 'red'" x2=".65" y2="1">
        <stop stop-color="#ff8971" />
        <stop offset=".48" stop-color="#ed4044" />
        <stop offset="1" stop-color="#a51333" />
      </linearGradient>
      <linearGradient :id="uid + 'gold'" x2=".4" y2="1">
        <stop stop-color="#fff5be" />
        <stop offset=".5" stop-color="#ffc855" />
        <stop offset="1" stop-color="#db7621" />
      </linearGradient>
      <radialGradient :id="uid + 'snow'" cx=".3" cy=".25" r=".8">
        <stop stop-color="#fffef5" />
        <stop offset=".65" stop-color="#ebf8ff" />
        <stop offset="1" stop-color="#97c6d8" />
      </radialGradient>
    </defs>
    <g v-if="art === 'candy'" transform="rotate(28 40 40)">
      <path d="M33 70V25a15 15 0 0 1 30 0v5" stroke="#9d3146" stroke-width="15" />
      <path d="M33 68V24a15 15 0 0 1 30 0v5" stroke="#fff3d8" stroke-width="14" />
      <path
        d="M26 62l14-9v9l-14 9zm0-18 14-9v9l-14 9zm0-18 16-8-2 9-14 8zM33 8l9 11 6-3-5-13zM53 3l-2 14 6 5 7-13zm3 22 13-5 1 8-13 5z"
        fill="#eb3241"
      />
      <path d="M29 65V24q0-15 16-18" stroke="white" stroke-width="2.5" opacity=".65" />
      <path d="M33 42Q6 19 8 43Q9 53 33 42Q58 24 56 43Q55 53 33 42L22 60M33 42l16 14" :stroke="gold" stroke-width="7" />
      <circle cx="33" cy="42" r="6" :fill="gold" />
    </g>
    <g v-else-if="art === 'gingerbread'" transform="rotate(-13 40 40)">
      <path
        d="M26 31a18 18 0 1 1 28 0l9-2c14-3 15 14 4 16l-12 3 9 13c7 12-9 20-16 10l-8-12-8 12c-7 10-23 2-16-10l9-13-12-3C2 43 3 26 17 29z"
        fill="#b9642b"
        stroke="#84431e"
        stroke-width="3"
      />
      <path
        d="M26 31a18 18 0 1 1 28 0l9-2c14-3 15 14 4 16l-12 3 9 13c7 12-9 20-16 10l-8-12-8 12c-7 10-23 2-16-10l9-13-12-3C2 43 3 26 17 29z"
        fill="#e6a350"
        stroke="#ffda8c"
        stroke-width="2"
        transform="translate(0 -2)"
      />
      <path
        d="M18 29q4 4 0 7t-1 7m45-14q-4 4 0 7t1 7M18 58q5-1 6 4t7 4m31-8q-5-1-6 4t-7 4M34 22q6 8 12 0"
        stroke="#fff9df"
        stroke-width="3"
      />
      <path d="M33 15h.1M47 15h.1" stroke="#562715" stroke-width="4.6" />
      <path d="M29 30l11 4 11-4v11l-11-5-11 5z" fill="#c92637" />
      <path d="M40 44h.1m-.1 8h.1" stroke="#167359" stroke-width="5.5" />
    </g>
    <g v-else-if="art === 'snowman'">
      <path d="M23 53 6 41m6 4v-9m44 16 18-15m-7 5v-9" stroke="#a05a31" stroke-width="4" />
      <ellipse cx="40" cy="56" rx="24" ry="21" :fill="snow" />
      <path d="M28 38q-4 17-13 17l2 13q16-1 21-25" :fill="red" />
      <path d="m18 59 6-2" stroke="#ffcc52" stroke-width="3" />
      <path d="M25 39q15 7 31-1" stroke="#a71f36" stroke-width="11" />
      <path d="M25 37q15 7 31-1" stroke="#ef3d40" stroke-width="9" />
      <circle cx="40" cy="26" r="17.5" :fill="snow" />
      <path d="M33 26h.1M47 26h.1M40 53h.1M40 64h.1" stroke="#26344a" stroke-width="4.8" />
      <path d="M39 29l15 4-15 2z" fill="#fa882e" />
      <path d="M29 31h1m19 0h1" stroke="#ffa495" stroke-width="4" />
      <path d="M22 19Q25-7 53 5l11 9q-10-4-10 7z" :fill="red" />
      <path d="M22 19q17-7 34 0" :stroke="snow" stroke-width="8" />
      <circle cx="64" cy="14" r="6.3" :fill="snow" />
    </g>
    <g v-else-if="art === 'stocking'" transform="rotate(16 40 40)">
      <path d="M47 16Q59-6 64 3q6 8-7 19" stroke="#fbd077" stroke-width="4" />
      <path d="M24 18v27h-8C-3 46 2 75 20 74l23-3q15-2 15-18V18z" :fill="red" />
      <path d="M17 45q17 9 10 28l-8 1C2 75-3 47 17 45M58 47q-16 5-13 24 15-6 13-24" fill="#f8d197" />
      <path d="M40 29v19m-9-14 18 9m0-9-18 9m5-13 4 4 4-4m-8 17 4-4 4 4" stroke="#fff2c9" stroke-width="2.8" />
      <rect x="18" y="9" width="46" height="16" rx="6" :fill="snow" />
      <path d="M54 17q-13 0-13-10 10 0 13 10 2-11 11-10 0 10-11 10" fill="#168053" />
      <circle cx="54" cy="18" r="4" fill="#e13735" />
    </g>
    <g v-else-if="art === 'reindeer'">
      <path
        d="M31 33Q12 23 20 6m-1 16Q8 20 6 12m18 15 7-12m18 18Q68 23 60 6m1 16q11-2 13-10M56 27l-7-12"
        stroke="#965437"
        stroke-width="7"
      />
      <path
        d="M26 40Q20 27 3 32q5 19 23 15m28-7q6-13 23-8-5 19-23 15"
        fill="#e29b60"
        stroke="#ffd390"
        stroke-width="3"
      />
      <path d="M18 48c0-32 44-32 44 0 9 32-53 32-44 0" fill="#d68a49" />
      <path d="M30 43h.1m20 0h.1" stroke="#542e2b" stroke-width="5" />
      <ellipse cx="40" cy="60" rx="21" ry="14" fill="#ffdda5" />
      <path d="M35 64q5 5 10 0" stroke="#7b3925" stroke-width="2" />
      <ellipse cx="40" cy="54" rx="10" ry="8" :fill="red" />
      <path d="M36 52l2-1" stroke="white" stroke-width="2.5" />
    </g>
    <g v-else-if="art === 'apple'">
      <path d="M40 28Q39 15 30 8" stroke="#793e23" stroke-width="5" />
      <path d="M40 21Q41 3 65 6 56 24 40 21" fill="#73b353" />
      <path d="M40 24C9 9 1 45 20 69q6 9 20 4 14 5 20-4C79 45 71 9 40 24" :fill="red" />
      <path d="M21 41q1-10 9-11" stroke="#ffcab3" stroke-width="5" />
      <path d="M11 46q29 10 58 0" stroke="#ffcb56" stroke-width="7" />
      <path d="M41 51Q19 28 19 47q0 10 22 4Q63 28 63 47q0 10-22 4L30 66m11-15 11 15" :stroke="gold" stroke-width="5" />
      <circle cx="41" cy="51" r="5" :fill="gold" />
    </g>
    <g v-else>
      <rect x="12" y="32" width="56" height="42" rx="5" :fill="golden ? gold : red" />
      <path d="M12 37h56v7H12z" fill="#6a1520" opacity=".35" />
      <path d="M34 36h12v38H34z" :fill="golden ? red : gold" />
      <g :class="{ lid: opened }">
        <path d="M40 26C-12 19 26-17 40 26 54-17 92 19 40 26" :stroke="golden ? red : gold" stroke-width="7" />
        <rect x="7" y="23" width="66" height="16" rx="4" :fill="golden ? gold : red" />
        <rect x="33" y="22" width="14" height="17" rx="1" :fill="golden ? red : gold" />
        <path d="M11 25h18m22 0h16" stroke="#fff6cd" opacity=".6" stroke-width="2" />
      </g>
    </g>
  </svg>
</template>
<script setup>
import { useId } from 'vue'
defineProps({ art: String, golden: Boolean, opened: Boolean })
const uid = useId()
const [red, gold, snow] = ['red', 'gold', 'snow'].map((name) => `url(#${uid}${name})`)
</script>
<style scoped>
.lid {
  transform-origin: 40px 30px;
  transform: translate(-6px, -20px) rotate(-14deg);
  transition: transform 0.4s ease-out;
}
@media (prefers-reduced-motion: reduce) {
  .lid {
    transition: none;
  }
}
</style>
