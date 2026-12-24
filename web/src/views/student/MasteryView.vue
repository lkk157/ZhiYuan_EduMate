<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Aim,
  Collection,
  Medal,
  Refresh,
  Warning,
} from '@element-plus/icons-vue'

import { getMastery } from '@/api/mastery'
import { formatDateTime } from '@/utils/format'
import {
  formatMastery,
  masteryBarColor,
  masteryLevelLabel,
  masteryLevelType,
} from '@/utils/mastery'

const loading = ref(false)
const courseOptions = ref([])
const selectedCourseId = ref('')

function emptySummary() {
  return {
    course_count: 0,
    knowledge_count: 0,
    observed_count: 0,
    unobserved_count: 0,
    weak_count: 0,
    average_mastery: null,
    prior: 0.25,
  }
}

function emptyData() {
  return {
    summary: emptySummary(),
    courses: [],
    recent_events: [],
  }
}

const data = ref(emptyData())
const summary = computed(() => ({ ...emptySummary(), ...(data.value.summary || {}) }))

const summaryCards = computed(() => [
  {
    label: '平均掌握度',
    value: formatMastery(summary.value.average_mastery),
    hint: summary.value.observed_count
      ? `基于 ${summary.value.knowledge_count} 个知识点`
      : `冷启动默认 ${formatMastery(summary.value.prior)}`,
    tone: 'blue',
    icon: Aim,
  },
  {
    label: '已评估知识点',
    value: `${summary.value.observed_count} / ${summary.value.knowledge_count}`,
    hint: '有答题或学习记录',
    tone: 'green',
    icon: Medal,
  },
  {
    label: '待加强知识点',
    value: summary.value.weak_count,
    hint: '已评估且掌握度低于 40%',
    tone: 'orange',
    icon: Warning,
  },
  {
    label: '在学课程',
    value: summary.value.course_count,
    hint: '已加入且已发布',
    tone: 'purple',
    icon: Collection,
  },
])

const hasCourses = computed(() => data.value.courses.length > 0)
const hasEvents = computed(() => data.value.recent_events.length > 0)

async function load() {
  loading.value = true
  try {
    const params = selectedCourseId.value
      ? { course_id: selectedCourseId.value }
      : undefined
    const body = await getMastery(params)
    const payload = body?.data || {}
    data.value = {
      ...emptyData(),
      ...payload,
      summary: { ...emptySummary(), ...(payload.summary || {}) },
    }
    if (!selectedCourseId.value) {
      courseOptions.value = (payload.courses || []).map((course) => ({
        value: String(course.course_id),
        label: course.title,
      }))
    }
  } catch (error) {
    ElMessage.error(error?.message || '加载掌握度失败')
  } finally {
    loading.value = false
  }
}

function onCourseChange() {
  load()
}

function refresh() {
  load()
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="em-page mastery-page">
    <div class="em-page-header">
      <div>
        <span class="em-eyebrow">KNOWLEDGE MASTERY</span>
        <h1>学习掌握度</h1>
        <p>基于你的答题与资料学习行为，估算各知识点的掌握程度，帮你找到需要巩固的内容。</p>
      </div>
      <el-button :icon="Refresh" :loading="loading" @click="refresh">刷新</el-button>
    </div>

    <section class="summary-grid">
      <article
        v-for="card in summaryCards"
        :key="card.label"
        class="summary-card em-card"
      >
        <div class="summary-icon" :class="`tone-${card.tone}`">
          <el-icon><component :is="card.icon" /></el-icon>
        </div>
        <div class="summary-body">
          <span>{{ card.label }}</span>
          <strong>{{ card.value }}</strong>
          <small>{{ card.hint }}</small>
        </div>
      </article>
    </section>

    <section class="toolbar em-card">
      <div class="toolbar-left">
        <el-select
          v-model="selectedCourseId"
          class="course-select"
          placeholder="全部课程"
          clearable
          @change="onCourseChange"
        >
          <el-option
            v-for="item in courseOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
        <span class="toolbar-hint">
          答题按简化 BKT 更新；完成资料按规则小幅提升；未评估知识点使用冷启动默认值
          {{ formatMastery(summary.prior) }}。
        </span>
      </div>
    </section>

    <section v-if="!loading && !hasCourses" class="empty-card em-card">
      <div class="empty-icon"><el-icon><Aim /></el-icon></div>
      <h3>还没有可分析的课程</h3>
      <p>加入课程并开始浏览资料、答题或提问后，这里会生成你的知识点掌握度。</p>
      <router-link to="/student/courses">
        <el-button type="primary">去加入课程</el-button>
      </router-link>
    </section>

    <section v-else class="course-list">
      <article
        v-for="course in data.courses"
        :key="course.course_id"
        class="course-card em-card"
      >
        <header class="course-head">
          <div class="course-main">
            <span class="em-eyebrow">COURSE MASTERY</span>
            <h2>{{ course.title }}</h2>
            <p>{{ course.description || '暂无课程简介' }}</p>
          </div>
          <div class="course-stat">
            <strong>{{ formatMastery(course.average_mastery) }}</strong>
            <span>平均掌握度</span>
            <small>
              已评估 {{ course.observed_count }} / {{ course.knowledge_count }} 个知识点
              <em v-if="course.weak_count"> · 待加强 {{ course.weak_count }}</em>
            </small>
          </div>
        </header>

        <div v-if="course.chapters.length" class="chapter-list">
          <section
            v-for="chapter in course.chapters"
            :key="chapter.id"
            class="chapter-block"
          >
            <div class="chapter-head">
              <h3>{{ chapter.title }}</h3>
              <span>
                {{ chapter.knowledge_count }} 知识点 · 章节平均
                {{ formatMastery(chapter.average_mastery) }}
              </span>
            </div>

            <div v-if="chapter.knowledges.length" class="knowledge-grid">
              <article
                v-for="item in chapter.knowledges"
                :key="item.knowledge_id"
                class="knowledge-card"
                :class="`level-${item.level}`"
              >
                <div class="knowledge-top">
                  <div class="knowledge-name">
                    <strong>{{ item.name }}</strong>
                    <small>{{ item.description || '暂无说明' }}</small>
                  </div>
                  <el-tag
                    size="small"
                    :type="masteryLevelType(item.level)"
                    effect="light"
                  >
                    {{ item.level_label || masteryLevelLabel(item.level) }}
                  </el-tag>
                </div>

                <div class="mastery-row">
                  <el-progress
                    :percentage="item.percent"
                    :stroke-width="8"
                    :show-text="false"
                    :color="masteryBarColor(item.level)"
                  />
                  <strong class="mastery-value">{{ item.percent }}%</strong>
                </div>

                <div class="knowledge-meta">
                  <span v-if="item.observed">
                    答题 {{ item.attempt_count }} 次 · 答对 {{ item.correct_count }} 次 · 完成资料
                    {{ item.study_count }} 次
                  </span>
                  <span v-else>尚未评估，采用冷启动默认值</span>
                  <span v-if="item.last_event_at" class="last-event">
                    最近：{{ item.last_event_label || '学习行为' }} ·
                    {{ formatDateTime(item.last_event_at) }}
                  </span>
                </div>
              </article>
            </div>
            <p v-else class="chapter-empty">本章暂无知识点。</p>
          </section>
        </div>
        <p v-else class="chapter-empty">课程尚未添加章节与知识点。</p>
      </article>
    </section>

    <section class="events-card em-card">
      <div class="section-head">
        <div>
          <span class="em-eyebrow">RECENT BEHAVIOUR</span>
          <h2>最近学习行为</h2>
        </div>
        <span class="section-note">
          {{ hasEvents ? `最近 ${data.recent_events.length} 条` : '暂无记录' }}
        </span>
      </div>

      <div v-if="hasEvents" class="event-list">
        <div
          v-for="event in data.recent_events"
          :key="event.id"
          class="event-row"
        >
          <el-tag size="small" effect="plain">{{ event.label }}</el-tag>
          <span class="event-summary">{{ event.summary }}</span>
          <span class="event-time">{{ formatDateTime(event.created_at) }}</span>
        </div>
      </div>
      <p v-else class="event-empty">
        浏览资料、完成资料、作答习题或向 AI 学伴提问后，这里会显示你的学习行为。
      </p>
    </section>
  </div>
</template>

<style scoped>
.mastery-page {
  display: grid;
  gap: 18px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.summary-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
}

.summary-icon {
  display: grid;
  width: 46px;
  height: 46px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 14px;
  font-size: 21px;
}

.tone-blue {
  background: #e8f2ff;
  color: #1677ff;
}

.tone-green {
  background: #e7f8ef;
  color: #16a34a;
}

.tone-orange {
  background: #fff3e6;
  color: #ea7a1c;
}

.tone-purple {
  background: #f1ecff;
  color: #6d4aff;
}

.summary-body {
  display: grid;
  gap: 3px;
  min-width: 0;
}

.summary-body span {
  color: var(--em-text-secondary);
  font-size: 12px;
}

.summary-body strong {
  font-size: 23px;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
}

.summary-body small {
  color: var(--em-text-muted);
  font-size: 11px;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 20px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 14px;
}

.course-select {
  width: 220px;
}

.toolbar-hint {
  color: var(--em-text-muted);
  font-size: 12px;
}

.course-list {
  display: grid;
  gap: 18px;
}

.course-card {
  display: grid;
  gap: 18px;
  padding: 22px 24px;
}

.course-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
}

.course-main h2 {
  margin-top: 4px;
  font-size: 21px;
}

.course-main p {
  margin-top: 6px;
  color: var(--em-text-secondary);
  font-size: 13px;
}

.course-stat {
  display: grid;
  flex: 0 0 auto;
  justify-items: end;
  gap: 2px;
  text-align: right;
}

.course-stat strong {
  color: var(--em-primary);
  font-size: 26px;
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}

.course-stat span {
  color: var(--em-text-secondary);
  font-size: 12px;
}

.course-stat small {
  margin-top: 4px;
  color: var(--em-text-muted);
  font-size: 11px;
}

.course-stat em {
  color: #ef6c3c;
  font-style: normal;
}

.chapter-list {
  display: grid;
  gap: 16px;
}

.chapter-block {
  display: grid;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid #eef2f8;
}

.chapter-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}

.chapter-head h3 {
  font-size: 15px;
}

.chapter-head span {
  color: var(--em-text-muted);
  font-size: 12px;
}

.knowledge-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.knowledge-card {
  display: grid;
  gap: 12px;
  padding: 16px 18px;
  border: 1px solid #eef2f8;
  border-radius: 14px;
  background: #fbfcff;
}

.knowledge-card.level-weak {
  border-color: #fee2e2;
  background: #fffafa;
}

.knowledge-card.level-strong {
  border-color: #dcfce7;
  background: #fafffc;
}

.knowledge-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.knowledge-name {
  display: grid;
  gap: 3px;
  min-width: 0;
}

.knowledge-name strong {
  font-size: 14px;
}

.knowledge-name small {
  color: var(--em-text-muted);
  font-size: 12px;
}

.mastery-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.mastery-row :deep(.el-progress) {
  flex: 1;
}

.mastery-value {
  flex: 0 0 auto;
  width: 42px;
  text-align: right;
  font-size: 14px;
  font-variant-numeric: tabular-nums;
}

.knowledge-meta {
  display: grid;
  gap: 4px;
  color: var(--em-text-muted);
  font-size: 11px;
}

.last-event {
  color: var(--em-text-secondary);
}

.chapter-empty {
  color: var(--em-text-muted);
  font-size: 13px;
}

.events-card {
  display: grid;
  gap: 14px;
  padding: 22px 24px;
}

.section-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
}

.section-head h2 {
  margin-top: 4px;
  font-size: 20px;
}

.section-note {
  color: var(--em-text-muted);
  font-size: 12px;
}

.event-list {
  display: grid;
  gap: 2px;
}

.event-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 4px;
  border-bottom: 1px solid #f1f5fb;
  font-size: 13px;
}

.event-row:last-child {
  border-bottom: none;
}

.event-summary {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.event-time {
  flex: 0 0 auto;
  color: var(--em-text-muted);
  font-size: 12px;
}

.event-empty {
  color: var(--em-text-muted);
  font-size: 13px;
}

.empty-card {
  display: flex;
  min-height: 240px;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 24px;
  text-align: center;
}

.empty-icon {
  display: grid;
  width: 64px;
  height: 64px;
  place-items: center;
  border-radius: 20px;
  background: var(--em-primary-soft);
  color: var(--em-primary);
  font-size: 28px;
}

.empty-card h3 {
  margin-top: 16px;
  font-size: 18px;
}

.empty-card p {
  max-width: 420px;
  margin: 8px 0 18px;
  color: var(--em-text-secondary);
  font-size: 13px;
}

@media (max-width: 1100px) {
  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .knowledge-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .summary-grid {
    grid-template-columns: 1fr;
  }

  .course-head,
  .chapter-head {
    flex-direction: column;
    align-items: flex-start;
  }

  .course-stat {
    justify-items: start;
    text-align: left;
  }

  .toolbar-left {
    align-items: stretch;
    flex-direction: column;
  }

  .course-select {
    width: 100%;
  }
}
</style>
