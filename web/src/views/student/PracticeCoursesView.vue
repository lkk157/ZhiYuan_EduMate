<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Collection, EditPen, Notebook, Reading, Right } from '@element-plus/icons-vue'

import { getPracticeCourses } from '@/api/exercise'

const loading = ref(false)
const courses = ref([])

function progressPercent(course) {
  if (!course.exercise_total) return 0
  return Math.round((course.answered / course.exercise_total) * 100)
}

function accuracyText(course) {
  if (!course.answered) return '—'
  return `${Math.round((course.correct / course.answered) * 100)}%`
}

async function load() {
  loading.value = true
  try {
    const body = await getPracticeCourses()
    courses.value = body?.data?.items || []
  } catch (error) {
    ElMessage.error(error?.message || '加载练习课程失败')
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="em-page practice-courses">
    <div class="em-page-header">
      <div>
        <span class="em-eyebrow">PRACTICE BY COURSE</span>
        <h1>习题练习</h1>
        <p>选择一门已加入的课程，开始练习该课程的习题并查看解析与错题。</p>
      </div>
    </div>

    <section v-loading="loading" class="course-grid">
      <router-link
        v-for="course in courses"
        :key="course.course_id"
        :to="`/student/practice/${course.course_id}`"
        class="course-card em-card"
      >
        <div class="course-cover">
          <span class="cover-letter">{{ course.title.slice(0, 1) }}</span>
          <el-tag type="primary" effect="dark" round>
            {{ course.exercise_total ? `${course.exercise_total} 道习题` : '暂无习题' }}
          </el-tag>
        </div>
        <div class="course-body">
          <div class="course-title-row">
            <h3>{{ course.title }}</h3>
            <el-icon class="go-icon"><Right /></el-icon>
          </div>
          <p class="course-desc">{{ course.description || '暂无课程简介' }}</p>
          <div class="course-meta">
            <span>教师 {{ course.teacher || '—' }}</span>
            <span>
              <el-icon><Collection /></el-icon>{{ course.chapter_count }} 章节
            </span>
            <span>
              <el-icon><Reading /></el-icon>{{ course.knowledge_count }} 知识点
            </span>
          </div>

          <div class="progress-block">
            <div class="progress-head">
              <span>练习进度</span>
              <strong>{{ course.answered }} / {{ course.exercise_total }}</strong>
            </div>
            <div class="progress-track">
              <span
                class="progress-fill"
                :style="{ width: `${progressPercent(course)}%` }"
              />
            </div>
          </div>

          <div class="practice-stats">
            <span>
              <strong>{{ course.answered }}</strong> 已作答
            </span>
            <span class="ok">
              <strong>{{ course.correct }}</strong> 答对
            </span>
            <span class="bad">
              <strong>{{ course.wrong }}</strong> 错题
            </span>
            <span class="rate">正确率 {{ accuracyText(course) }}</span>
          </div>
        </div>
      </router-link>

      <div v-if="!loading && !courses.length" class="empty-card em-card">
        <div class="empty-icon"><el-icon><Notebook /></el-icon></div>
        <h3>还没有可练习的课程</h3>
        <p>先使用教师提供的邀请码加入课程，课程的习题会自动出现在这里。</p>
        <router-link to="/student/courses">
          <el-button type="primary" :icon="EditPen">去加入课程</el-button>
        </router-link>
      </div>
    </section>
  </div>
</template>

<style scoped>
.practice-courses {
  display: grid;
  gap: 20px;
}

.course-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
  min-height: 220px;
}

.course-card {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  transition: transform 0.16s ease, box-shadow 0.16s ease;
}

.course-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--em-shadow-float);
}

.course-cover {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 20px;
  background: linear-gradient(135deg, #e8f2ff, #f5f9ff);
}

.cover-letter {
  display: grid;
  width: 46px;
  height: 46px;
  place-items: center;
  border-radius: 14px;
  background: var(--em-primary);
  color: #fff;
  font-size: 20px;
  font-weight: 750;
}

.course-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  padding: 18px 20px 20px;
}

.course-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.course-title-row h3 {
  overflow: hidden;
  font-size: 17px;
  letter-spacing: -0.01em;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.go-icon {
  flex: 0 0 auto;
  color: var(--em-text-muted);
}

.course-desc {
  display: -webkit-box;
  overflow: hidden;
  margin-top: 8px;
  color: var(--em-text-secondary);
  font-size: 12px;
  line-height: 1.6;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  min-height: 38px;
}

.course-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 12px;
  color: var(--em-text-muted);
  font-size: 12px;
}

.course-meta span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.progress-block {
  margin-top: 16px;
}

.progress-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--em-text-secondary);
  font-size: 12px;
}

.progress-head strong {
  color: var(--em-text);
  font-weight: 650;
}

.progress-track {
  height: 8px;
  margin-top: 8px;
  overflow: hidden;
  border-radius: 999px;
  background: #eef3fb;
}

.progress-fill {
  display: block;
  height: 100%;
  min-width: 0;
  border-radius: 999px;
  background: linear-gradient(90deg, #1677ff, #5aa6ff);
  transition: width 0.3s ease;
}

.practice-stats {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 14px;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px dashed var(--em-border);
  color: var(--em-text-muted);
  font-size: 12px;
}

.practice-stats strong {
  color: var(--em-text);
  font-size: 14px;
}

.practice-stats .ok strong {
  color: #16a34a;
}

.practice-stats .bad strong {
  color: #ef4444;
}

.practice-stats .rate {
  margin-left: auto;
  color: var(--em-text-secondary);
}

.empty-card {
  display: flex;
  min-height: 260px;
  grid-column: 1 / -1;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 36px 24px;
  text-align: center;
}

.empty-icon {
  display: grid;
  width: 62px;
  height: 62px;
  place-items: center;
  border-radius: 18px;
  background: var(--em-primary-soft);
  color: var(--em-primary);
  font-size: 26px;
}

.empty-card h3 {
  margin-top: 16px;
  font-size: 17px;
}

.empty-card p {
  max-width: 380px;
  margin: 8px 0 18px;
  color: var(--em-text-secondary);
  font-size: 13px;
}

@media (max-width: 1180px) {
  .course-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 760px) {
  .course-grid {
    grid-template-columns: 1fr;
  }
}
</style>
