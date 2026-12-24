<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Collection, EditPen, FolderOpened, Plus, Reading, Right } from '@element-plus/icons-vue'

import { getExerciseCourses } from '@/api/exercise'
import { courseStatusLabel, courseStatusType } from '@/utils/course'
import { EXERCISE_TYPE_META } from '@/utils/exercise'
import { formatDateTime } from '@/utils/format'

const loading = ref(false)
const courses = ref([])

const typeEntries = Object.entries(EXERCISE_TYPE_META).map(([key, meta]) => ({
  key,
  label: meta.label,
  type: meta.type,
}))

async function load() {
  loading.value = true
  try {
    const body = await getExerciseCourses()
    courses.value = body?.data?.items || []
  } catch (error) {
    ElMessage.error(error?.message || '加载题库课程失败')
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="em-page exercise-courses">
    <div class="em-page-header">
      <div>
        <span class="em-eyebrow">EXERCISE BANK</span>
        <h1>题库管理</h1>
        <p>按课程分类管理题库：进入对应课程添加习题，或通过 Word 文档批量导入并自动识别题目。</p>
      </div>
      <router-link to="/teacher/courses">
        <el-button :icon="Plus">前往课程管理</el-button>
      </router-link>
    </div>

    <section v-loading="loading" class="course-grid">
      <router-link
        v-for="course in courses"
        :key="course.course_id"
        :to="`/teacher/exercises/${course.course_id}`"
        class="course-card em-card"
      >
        <div class="course-cover" :class="`cover-${course.status}`">
          <div class="cover-left">
            <span class="cover-letter">{{ course.title.slice(0, 1) }}</span>
            <div class="cover-title">
              <h3>{{ course.title }}</h3>
              <span>共 {{ course.exercise_total }} 道习题</span>
            </div>
          </div>
          <el-tag :type="courseStatusType(course.status)" effect="dark" round>
            {{ courseStatusLabel(course.status) }}
          </el-tag>
        </div>

        <div class="course-body">
          <p class="course-desc">{{ course.description || '暂无课程简介' }}</p>
          <div class="course-meta">
            <span><el-icon><Collection /></el-icon>{{ course.chapter_count }} 章节</span>
            <span><el-icon><Reading /></el-icon>{{ course.knowledge_count }} 知识点</span>
            <span>
              <el-icon><FolderOpened /></el-icon>
              最近更新 {{ course.updated_at ? formatDateTime(course.updated_at) : '—' }}
            </span>
          </div>

          <div class="type-grid">
            <div v-for="entry in typeEntries" :key="entry.key" class="type-cell">
              <span>{{ entry.label }}</span>
              <strong>{{ course.type_counts?.[entry.key] ?? 0 }}</strong>
            </div>
          </div>

          <div class="card-foot">
            <span class="foot-hint">
              {{ course.exercise_total ? '管理习题与导入' : '还没有习题，点击开始建设题库' }}
            </span>
            <span class="foot-action">
              <el-icon><EditPen /></el-icon>
              进入题库
              <el-icon><Right /></el-icon>
            </span>
          </div>
        </div>
      </router-link>

      <div v-if="!loading && !courses.length" class="empty-card em-card">
        <div class="empty-icon"><el-icon><FolderOpened /></el-icon></div>
        <h3>还没有创建的课程</h3>
        <p>先在「课程管理」中创建课程，再回到这里为课程添加或导入习题。</p>
        <router-link to="/teacher/courses">
          <el-button type="primary" :icon="Plus">去创建课程</el-button>
        </router-link>
      </div>
    </section>
  </div>
</template>

<style scoped>
.exercise-courses {
  display: grid;
  gap: 20px;
}

.course-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
  min-height: 240px;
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
  gap: 12px;
  padding: 18px 20px;
  background: linear-gradient(135deg, #eef5ff, #f7faff);
}

.cover-draft {
  background: linear-gradient(135deg, #f2f5f9, #fafcff);
}

.cover-pending {
  background: linear-gradient(135deg, #fff7e8, #fffcf5);
}

.cover-rejected {
  background: linear-gradient(135deg, #fff1f1, #fffafa);
}

.cover-left {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 12px;
}

.cover-letter {
  display: grid;
  width: 44px;
  height: 44px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 13px;
  background: var(--em-primary);
  color: #fff;
  font-size: 19px;
  font-weight: 750;
}

.cover-title {
  min-width: 0;
}

.cover-title h3 {
  overflow: hidden;
  font-size: 16px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cover-title span {
  color: var(--em-text-muted);
  font-size: 12px;
}

.course-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  padding: 16px 20px 18px;
}

.course-desc {
  display: -webkit-box;
  overflow: hidden;
  min-height: 36px;
  color: var(--em-text-secondary);
  font-size: 12px;
  line-height: 1.55;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.course-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;
  margin-top: 10px;
  color: var(--em-text-muted);
  font-size: 12px;
}

.course-meta span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.type-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
  margin-top: 14px;
}

.type-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 6px;
  border-radius: 10px;
  background: #f7faff;
  text-align: center;
}

.type-cell span {
  color: var(--em-text-muted);
  font-size: 11px;
}

.type-cell strong {
  color: var(--em-text);
  font-size: 17px;
  font-weight: 700;
}

.card-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: auto;
  padding-top: 14px;
  border-top: 1px dashed var(--em-border);
  color: var(--em-text-muted);
  font-size: 12px;
}

.foot-hint {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.foot-action {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  gap: 4px;
  color: var(--em-primary);
  font-weight: 600;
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
