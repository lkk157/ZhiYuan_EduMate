<script setup>
defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '功能开发中，敬请期待。' },
})
</script>

<template>
  <div class="em-page">
    <div class="em-page-header">
      <div>
        <span class="em-eyebrow">COMING SOON</span>
        <h1>{{ title }}</h1>
        <p>{{ description }}</p>
      </div>
    </div>

    <div class="placeholder-card em-card">
      <div class="placeholder-icon">
        <el-icon><Tools /></el-icon>
      </div>
      <h3>功能开发中</h3>
      <p>该功能正在开发中，完成后会第一时间开放使用，敬请期待。</p>
    </div>
  </div>
</template>

<style scoped>
.placeholder-card {
  display: flex;
  min-height: 380px;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 28px;
  text-align: center;
}

.placeholder-icon {
  display: grid;
  width: 68px;
  height: 68px;
  place-items: center;
  border-radius: 22px;
  background: var(--em-primary-soft);
  color: var(--em-primary);
  font-size: 28px;
}

.placeholder-card h3 {
  margin-top: 18px;
  font-size: 19px;
}

.placeholder-card > p {
  max-width: 460px;
  margin-top: 8px;
  color: var(--em-text-secondary);
}
</style>
