<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'

import { getCourse } from '@/api/course'
import { listMistakes, listPractice, submitExercise } from '@/api/exercise'
import {
  EXERCISE_TYPE_OPTIONS,
  JUDGE_OPTIONS,
  exerciseTypeLabel,
  exerciseTypeType,
  formatAnswer,
  formatCorrectAnswer,
  optionKey,
  resultMeta,
} from '@/utils/exercise'
import { formatDateTime } from '@/utils/format'

const route = useRoute()
const courseId = String(route.params.courseId || '')

const loading = ref(false)
const courseTitle = ref('')
const chapters = ref([])
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const summary = ref({ total: 0, answered: 0, correct: 0, wrong: 0 })
const filters = reactive({ chapterId: '', type: '' })
const tab = ref('all')
const drafts = reactive({})
const submittingId = ref(null)

const isWrongTab = computed(() => tab.value === 'wrong')

const summaryCards = computed(() => [
  { label: '题目总数', value: summary.value.total, tone: 'blue' },
  { label: '已作答', value: summary.value.answered, tone: 'green' },
  { label: '答对', value: summary.value.correct, tone: 'purple' },
  { label: '答错', value: summary.value.wrong, tone: 'orange' },
])

function initDrafts(list) {
  Object.keys(drafts).forEach((key) => delete drafts[key])
  list.forEach((item) => {
    if (item.answered) return
    drafts[item.id] = item.type === 'multiple' ? [] : ''
  })
}

async function loadCourse() {
  try {
    const body = await getCourse(courseId)
    courseTitle.value = body?.data?.title || ''
    chapters.value = body?.data?.chapters || []
  } catch (error) {
    ElMessage.error(error?.message || '加载课程失败')
  }
}

async function load() {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value,
      course_id: courseId,
    }
    let body
    if (isWrongTab.value) {
      body = await listMistakes(params)
    } else {
      body = await listPractice({
        ...params,
        chapter_id: filters.chapterId || undefined,
        type: filters.type || undefined,
        only_unanswered: tab.value === 'unanswered' ? true : undefined,
      })
    }
    const data = body?.data || {}
    items.value = data.items || []
    total.value = data.total || 0
    summary.value = data.summary || { total: 0, answered: 0, correct: 0, wrong: 0 }
    initDrafts(items.value)
  } catch (error) {
    ElMessage.error(error?.message || '加载习题失败')
  } finally {
    loading.value = false
  }
}

function reload() {
  page.value = 1
  load()
}

function onChapterChange() {
  reload()
}

function onTypeChange() {
  reload()
}

function onTabChange() {
  reload()
}

function canSubmit(item) {
  const value = drafts[item.id]
  if (item.type === 'multiple') return Array.isArray(value) && value.length > 0
  return typeof value === 'string' && value.trim().length > 0
}

function answeredOptions(item) {
  if (item.type === 'judge') return JUDGE_OPTIONS
  if (item.type === 'single' || item.type === 'multiple') return item.options || []
  return []
}

function isOptionSelected(item, key) {
  if (item.type === 'multiple') {
    return Array.isArray(item.my_answer) && item.my_answer.includes(key)
  }
  return String(item.my_answer ?? '') === String(key)
}

function isOptionCorrect(item, key) {
  if (item.type === 'multiple') {
    return Array.isArray(item.correct_answer) && item.correct_answer.includes(key)
  }
  return String(item.correct_answer ?? '') === String(key)
}

function optionState(item, key) {
  const selected = isOptionSelected(item, key)
  const correct = isOptionCorrect(item, key)
  return {
    selected,
    correct,
    className: correct ? 'is-correct' : selected ? 'is-wrong' : '',
  }
}

async function submit(item) {
  if (!canSubmit(item)) {
    ElMessage.warning('请先作答')
    return
  }
  submittingId.value = item.id
  try {
    const value = drafts[item.id]
    const answer = item.type === 'multiple' ? [...value].sort() : String(value).trim()
    const body = await submitExercise(item.id, answer)
    const result = body?.data || {}
    const suffix = result.grading_feedback ? `（${result.grading_feedback}）` : ''
    if (result.is_correct) {
      ElMessage.success(`回答正确，得 ${result.my_score} 分${suffix}`)
    } else if (result.my_score > 0) {
      ElMessage.success(`部分正确，得 ${result.my_score} 分${suffix}`)
    } else {
      ElMessage.error(`回答错误${suffix}，看看解析吧`)
    }
    await load()
  } catch (error) {
    ElMessage.error(error?.message || '提交答案失败')
  } finally {
    submittingId.value = null
  }
}

onMounted(async () => {
  await loadCourse()
  await load()
})
</script>

<template>
  <div class="em-page student-practice">
    <div class="em-page-header">
      <div>
        <router-link to="/student/practice" class="back-link">
          <el-icon><ArrowLeft /></el-icon>
          返回课程列表
        </router-link>
        <span class="em-eyebrow">PRACTICE &amp; REVIEW</span>
        <h1>{{ courseTitle || '课程练习' }}</h1>
        <p>按章节与题型练习本课程习题，提交后立即判分并展示答案解析，做错的题目自动进入错题本。</p>
      </div>
    </div>

    <section class="summary-grid">
      <article v-for="card in summaryCards" :key="card.label" class="summary-card em-card">
        <span class="summary-label">{{ card.label }}</span>
        <strong class="summary-value" :class="`tone-${card.tone}`">{{ card.value }}</strong>
      </article>
    </section>

    <section class="toolbar em-card">
      <div class="toolbar-left">
        <el-select
          v-model="filters.chapterId"
          placeholder="全部章节"
          clearable
          :disabled="isWrongTab || !chapters.length"
          class="filter-select"
          @change="onChapterChange"
        >
          <el-option
            v-for="chapter in chapters"
            :key="chapter.id"
            :label="chapter.title"
            :value="String(chapter.id)"
          />
        </el-select>
        <el-select
          v-model="filters.type"
          placeholder="全部题型"
          clearable
          :disabled="isWrongTab"
          class="filter-select type-select"
          @change="onTypeChange"
        >
          <el-option
            v-for="option in EXERCISE_TYPE_OPTIONS"
            :key="option.value"
            :label="option.label"
            :value="option.value"
          />
        </el-select>
      </div>
      <el-radio-group v-model="tab" @change="onTabChange">
        <el-radio-button value="all">全部习题</el-radio-button>
        <el-radio-button value="unanswered">未作答</el-radio-button>
        <el-radio-button value="wrong">错题本</el-radio-button>
      </el-radio-group>
    </section>

    <section v-loading="loading" class="exercise-list">
      <article v-for="item in items" :key="item.id" class="exercise-card em-card">
        <header class="exercise-head">
          <div class="exercise-meta">
            <el-tag :type="exerciseTypeType(item.type)" effect="light" round>
              {{ exerciseTypeLabel(item.type) }}
            </el-tag>
            <span class="meta-text">
              {{ item.course_title }}
              <template v-if="item.chapter_title"> · {{ item.chapter_title }}</template>
              <template v-if="item.knowledge_title"> · {{ item.knowledge_title }}</template>
            </span>
            <span class="difficulty-text">难度 {{ item.difficulty }}</span>
          </div>
          <el-tag :type="resultMeta(item).type" effect="light" round>
            {{ resultMeta(item).label }}
          </el-tag>
        </header>

        <h3 class="stem">{{ item.stem }}</h3>

        <template v-if="!item.answered">
          <div class="answer-area">
            <el-radio-group
              v-if="item.type === 'single'"
              v-model="drafts[item.id]"
              class="option-group"
            >
              <el-radio
                v-for="(option, index) in item.options"
                :key="option.key"
                :value="option.key"
                class="option-item"
              >
                {{ optionKey(index) }}. {{ option.text }}
              </el-radio>
            </el-radio-group>

            <el-checkbox-group
              v-else-if="item.type === 'multiple'"
              v-model="drafts[item.id]"
              class="option-group"
            >
              <el-checkbox
                v-for="(option, index) in item.options"
                :key="option.key"
                :value="option.key"
                class="option-item"
              >
                {{ optionKey(index) }}. {{ option.text }}
              </el-checkbox>
            </el-checkbox-group>

            <el-radio-group
              v-else-if="item.type === 'judge'"
              v-model="drafts[item.id]"
              class="option-group"
            >
              <el-radio value="true" class="option-item">正确</el-radio>
              <el-radio value="false" class="option-item">错误</el-radio>
            </el-radio-group>

            <el-input
              v-else
              v-model="drafts[item.id]"
              type="textarea"
              :rows="3"
              maxlength="2000"
              show-word-limit
              placeholder="请输入你的答案"
            />
          </div>

          <div class="exercise-foot">
            <span class="submit-hint">提交后自动判分并展示答案解析</span>
            <el-button
              type="primary"
              :loading="submittingId === item.id"
              :disabled="!canSubmit(item)"
              @click="submit(item)"
            >
              提交答案
            </el-button>
          </div>
        </template>

        <template v-else>
          <div v-if="answeredOptions(item).length" class="option-group read-only">
            <div
              v-for="(option, index) in answeredOptions(item)"
              :key="option.key"
              class="option-item read-only"
              :class="optionState(item, option.key).className"
            >
              <span v-if="item.type !== 'judge'" class="option-key">
                {{ optionKey(index) }}
              </span>
              <span class="option-text">{{ option.text }}</span>
              <el-tag
                v-if="optionState(item, option.key).selected && optionState(item, option.key).correct"
                size="small"
                type="success"
                effect="light"
                round
              >
                我的选择 · 正确
              </el-tag>
              <el-tag
                v-else-if="optionState(item, option.key).selected"
                size="small"
                type="danger"
                effect="light"
                round
              >
                我的选择
              </el-tag>
              <el-tag
                v-else-if="optionState(item, option.key).correct"
                size="small"
                type="success"
                effect="light"
                round
              >
                正确答案
              </el-tag>
            </div>
          </div>

          <div
            class="result-panel"
            :class="{
              correct: item.is_correct,
              partial: !item.is_correct && item.my_score > 0,
            }"
          >
            <div class="result-row">
              <span>我的答案</span>
              <strong>{{ formatAnswer(item, item.my_answer) }}</strong>
            </div>
            <div class="result-row">
              <span>正确答案</span>
              <strong>{{ formatCorrectAnswer(item) }}</strong>
            </div>
            <div
              v-if="item.type === 'short' && (item.keywords?.length || item.matched_keywords?.length)"
              class="result-row"
            >
              <span>命中关键词</span>
              <strong v-if="item.matched_keywords?.length">
                {{ item.matched_keywords.join('、') }}
              </strong>
              <strong v-else>未命中</strong>
            </div>
            <p v-if="item.analysis" class="analysis">
              <span>解析</span>{{ item.analysis }}
            </p>
          </div>
          <div class="exercise-foot">
            <span class="submit-hint">提交于 {{ formatDateTime(item.submitted_at) }}</span>
          </div>
        </template>
      </article>

      <div v-if="!loading && !items.length" class="empty-card em-card">
        <el-empty
          :description="
            isWrongTab ? '太棒了，当前没有错题。' : '当前筛选下暂无习题，换个条件试试。'
          "
        />
      </div>
    </section>

    <div v-if="total > pageSize" class="pagination-row">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next"
        @current-change="load"
      />
    </div>
  </div>
</template>

<style scoped>
.student-practice {
  display: grid;
  gap: 18px;
}

.back-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 10px;
  color: var(--em-primary);
  font-size: 13px;
  font-weight: 600;
}

.back-link .el-icon {
  font-size: 14px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.summary-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 18px 22px;
}

.summary-label {
  color: var(--em-text-secondary);
  font-size: 12px;
}

.summary-value {
  font-size: 26px;
  font-weight: 750;
  line-height: 1.1;
}

.tone-blue { color: #1677ff; }
.tone-green { color: #16a34a; }
.tone-purple { color: #7c5cff; }
.tone-orange { color: #ea8a0a; }

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 16px 20px;
}

.toolbar-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.filter-select {
  width: 170px;
}

.type-select {
  width: 130px;
}

.exercise-list {
  display: grid;
  gap: 16px;
}

.exercise-card {
  padding: 22px 24px;
}

.exercise-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.exercise-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.meta-text,
.difficulty-text {
  color: var(--em-text-muted);
  font-size: 12px;
}

.difficulty-text {
  padding: 2px 8px;
  border-radius: 999px;
  background: #f4f7fc;
}

.stem {
  margin-top: 14px;
  font-size: 16px;
  font-weight: 600;
  line-height: 1.6;
  white-space: pre-wrap;
}

.answer-area {
  margin-top: 16px;
}

.option-group {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  width: 100%;
}

.option-item {
  width: 100%;
  height: auto;
  margin-right: 0;
  padding: 8px 12px;
  border-radius: 10px;
}

.option-group.read-only {
  gap: 8px;
  margin-top: 14px;
}

.option-item.read-only {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid #e8effa;
  background: #fbfdff;
  font-size: 13px;
  line-height: 1.5;
}

.option-item.read-only .option-key {
  display: grid;
  width: 24px;
  height: 24px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 7px;
  background: var(--em-primary-soft);
  color: var(--em-primary);
  font-size: 12px;
  font-weight: 700;
}

.option-item.read-only .option-text {
  flex: 1;
  min-width: 0;
}

.option-item.read-only.is-correct {
  border-color: #bfe8cf;
  background: #f4fcf7;
}

.option-item.read-only.is-wrong {
  border-color: #f6c9c9;
  background: #fff6f6;
}

.exercise-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 18px;
}

.submit-hint {
  color: var(--em-text-muted);
  font-size: 12px;
}

.result-panel {
  display: grid;
  gap: 10px;
  margin-top: 16px;
  padding: 16px 18px;
  border: 1px solid #edf2fa;
  border-radius: 14px;
  background: #f8faff;
}

.result-panel.correct {
  border-color: #c9eed7;
  background: #f4fcf7;
}

.result-panel.partial {
  border-color: #f8e2b6;
  background: #fffaf0;
}

.result-row {
  display: flex;
  gap: 12px;
  font-size: 13px;
}

.result-row span {
  flex: 0 0 76px;
  color: var(--em-text-muted);
}

.result-row strong {
  color: var(--em-text);
  font-weight: 600;
  white-space: pre-wrap;
}

.analysis {
  margin: 4px 0 0;
  padding-top: 10px;
  border-top: 1px dashed #e3ebf6;
  color: #52637a;
  font-size: 13px;
  line-height: 1.7;
}

.analysis span {
  display: inline-block;
  margin-right: 10px;
  color: var(--em-primary);
  font-weight: 600;
}

.empty-card {
  padding: 28px 20px;
}

.pagination-row {
  display: flex;
  justify-content: center;
}

@media (max-width: 1180px) {
  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 760px) {
  .summary-grid {
    grid-template-columns: 1fr;
  }

  .filter-select,
  .type-select {
    width: 100%;
  }

  .exercise-head {
    flex-direction: column;
  }
}
</style>
