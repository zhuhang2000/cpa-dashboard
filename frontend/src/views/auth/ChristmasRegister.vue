<template>
  <main class="christmas theme-light">
    <div class="invitation">
      <section class="scene">
        <Pendants class="pendants" aria-hidden="true" />
        <div class="site-name"><Icon name="logo" :size="20" />{{ siteStore.siteName }}</div>
        <h1>圣诞邀请函</h1>
        <PresentBox class="present" art="stocking" open />
        <p v-if="offer" class="reward">
          你和好友各得 <strong>${{ base + offer.bonus }}</strong>
        </p>
      </section>
      <section class="signup">
        <header>
          <h2 class="auth-title">创建账号</h2>
          <RouterLink to="/register">普通注册</RouterLink>
        </header>
        <Register christmas />
      </section>
    </div>
  </main>
</template>

<script setup>
import { computed } from 'vue'
import Icon from '@/components/base/Icon.vue'
import Pendants from '@/components/events/christmas/Pendants.vue'
import PresentBox from '@/components/events/christmas/PresentBox.vue'
import { siteStore } from '@/stores'
import Register from './Register.vue'

const offer = computed(() => siteStore.christmasInvite)
const base = computed(() => siteStore.status?.invite_bonus)
</script>

<style scoped>
.christmas {
  --accent: #13634e;
  --accent-hover: #0e503e;
  --accent-active: #093f31;
  --accent-text: #12614a;
  --accent-soft: #e4f1eb;
  --text: #103d32;
  --text-2: #25463b;
  --border-strong: #d1dcd5;
  position: relative;
  min-height: 100dvh;
  display: grid;
  place-items: center;
  padding: 32px;
  background: radial-gradient(ellipse at 50% 25%, #24725d, transparent 68%), #052e2a;
  color: var(--text);
}
.christmas::before,
.scene::before {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background:
    radial-gradient(circle, #fff9 1px, transparent 1.6px) 0 0 / 73px 83px,
    radial-gradient(circle, #ffe8ac99 1.2px, transparent 2px) 15px 35px / 127px 111px,
    radial-gradient(circle, #fff5 0.8px, transparent 1.4px) 30px 20px / 51px 47px;
  opacity: 0.5;
}
.invitation {
  position: relative;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  width: min(100%, 940px);
  overflow: hidden;
  border-radius: 24px;
  box-shadow:
    0 0 0 1px #efcf8959,
    0 30px 90px #001d1ab3;
}
.scene {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 38px 18px 136px;
  color: #fff6dd;
  text-align: center;
  background:
    url('@/components/events/christmas/village.svg') center bottom / 100% auto no-repeat,
    radial-gradient(ellipse at 50% 50%, #237968, transparent 68%),
    linear-gradient(#082f2d, #125948);
}
.pendants {
  position: absolute;
  inset: 0 0 auto;
  width: 100%;
}
.site-name {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
}
h1 {
  margin: 28px 0 16px;
  font:
    700 clamp(34px, 4vw, 48px) / 1.3 'Songti SC',
    SimSun,
    serif;
  letter-spacing: 0.1em;
  text-indent: 0.1em;
}
.present {
  width: min(100%, 370px);
  overflow: visible;
}
.reward {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 22px;
  font-weight: 600;
  line-height: 1;
}
.reward strong {
  color: #ffdf91;
  font-size: 48px;
  font-weight: 700;
}
.signup {
  padding: 40px clamp(28px, 5vw, 58px);
  background: #fffcf6;
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 22px;
}
.signup :deep(.input) {
  height: 42px;
}
.signup :deep(#reg-invite) {
  font-family: var(--mono);
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--accent-text);
}
@media (max-width: 760px) {
  .christmas {
    padding: 0;
    align-items: start;
    background: #fffcf6;
  }
  .invitation {
    grid-template-columns: minmax(0, 1fr);
    border-radius: 0;
    box-shadow: none;
  }
  .scene {
    padding: 22px 12px 26px;
    background: radial-gradient(ellipse at bottom, #1c705b, #082f2d);
  }
  .pendants {
    width: min(100%, 420px);
    margin: auto;
  }
  .present {
    display: none;
  }
  h1 {
    margin: 14px 0 4px;
    font-size: 30px;
  }
  .reward {
    font-size: 17px;
  }
  .reward strong {
    font-size: 32px;
  }
  .signup {
    width: min(100%, 470px);
    margin: auto;
    padding: 24px;
  }
  .signup :deep(.input) {
    font-size: 16px;
  }
}
</style>
