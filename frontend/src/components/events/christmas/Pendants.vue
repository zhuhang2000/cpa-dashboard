<template>
  <svg viewBox="0 0 360 130" fill="none" stroke="#f9dc95">
    <g v-for="([x, y], i) in pendants" :key="i" :transform="`translate(${x},${y})`">
      <path d="M0 0V-110" opacity=".64" />
      <circle cy="-7" r="1.8" fill="#ffdb89" />
      <path v-if="i % 2" d="M0 0 3 7 10 7 4 12 6 19 0 15-6 19-4 12-10 7-3 7Z" fill="#ffc66a" />
      <g v-else>
        <rect x="-3" width="6" height="5" fill="#ffc656" />
        <circle cy="14" r="10" fill="#b72630" />
        <path d="M-9 11 9 17M-9 17 9 11M-6 10l2-2" />
      </g>
    </g>
  </svg>
</template>
<script setup>
const pendants = [
  [35, 56],
  [68, 27],
  [276, 37],
  [316, 73],
]
</script>
