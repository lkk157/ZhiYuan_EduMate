<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { listCourses } from '@/api/course'
import { listMaterials } from '@/api/material'
import { courseStatusLabel, courseStatusType } from '@/utils/course'
import { formatDateTime } from '@/utils/format'
import {
  indexStatusLabel,
  indexStatusType,
  materialStatusLabel,
  materialStatusType,
} from '@/utils/material'

const loading = ref(false)
const courseTotal = ref(null)
const approvedCourseCount = ref(null)
const studentSeatCount = ref(null)
const pendingMaterialCount = ref(null)
const indexedMaterialCount = ref(null)
const failedMaterialCount = ref(null)
const recentCourses = ref([])
const recentMaterials = ref([])

const actions = [
  { title: '创建课程', text: '搭建章节与知识点，提交管理员审核', path: '/teacher/courses', icon: 'Plus' },
  { title: '上传资料', text: '上传课件，审核通过后自动建立 RAG 索引', path: '/teacher/materials', icon: 'UploadFilled' },
  { title: '题库管理', text: '按课程维护习题，支持自动判分与解析', path: '/teacher/exercises', icon: 'EditPen' },
]

const stats = computed(() => [
  {
    label: '我的课程',
    value: courseTotal.value ?? '—',
    hint:
      approvedCourseCount.value === null
        ? '课程创建与发布'
        : `已发布 ${approvedCourseCount.value} 门`,
    icon: 'Notebook',
    tone: 'blue',
  },
  {
    label: '待审核资料',
    value: pendingMaterialCount.value ?? '—',
    hint:
      pendingMaterialCount.value === null || pendingMaterialCount.value > 0
        ? '等待管理员审核'
        : '暂无待审核资料',
    icon: 'DocumentChecked',
    tone: 'orange',
  },
  {
    label: '选课人次',
    value: studentSeatCount.value ?? '—',
    hint: '各课程学生数累计',
    icon: 'User',
    tone: 'green',
  },
  {
    label: '已索引资料',
    value: indexedMaterialCount.value ?? '—',
    hint: failedMaterialCount.value
      ? `另有 ${failedMaterialCount.value} 份索引失败`
      : '可供学生问答引用',
    icon: 'Collection',
    tone: 'purple',
  },
])

const activities = computed(() => {
  const courseItems = recentCourses.value.map((course) => ({
    key: `course-${course.id}`,
    title: course.title,
    meta: `创建课程 · ${course.chapter_count} 章节 · ${course.knowledge_count} 知识点`,
    tag: courseStatusLabel(course.status),
    tagType: courseStatusType(course.status),
    time: course.created_at,
    to: `/teacher/courses/${course.id}`,
  }))
  const materialItems = recentMaterials.value.map((material) => {
    const approved = material.status === 'approved'
    return {
      key: `material-${material.id}`,
      title: material.title,
      meta: `上传资料 · ${material.course_title || '未关联课程'}`,
      tag: approved
        ? indexStatusLabel(material.index_status)
        : materialStatusLabel(material.status),
      tagType: approved
        ? indexStatusType(material.index_status)
        : materialStatusType(material.status),
      time: material.created_at,
      to: '/teacher/materials',
    }
  })
  return [...courseItems, ...materialItems]
    .sort((a, b) => new Date(b.time).getTime() - new Date(a.time).getTime())
    .slice(0, 6)
})

async function load() {
  loading.value = true
  const [courses, recent, pending, indexed, failed] = await Promise.allSettled([
    listCourses({ page: 1, page_size: 100 }),
    listMaterials({ page: 1, page_size: 6 }),
    listMaterials({ status: 'pending', page: 1, page_size: 1 }),
    listMaterials({ index_status: 'indexed', page: 1, page_size: 1 }),
    listMaterials({ index_status: 'failed', page: 1, page_size: 1 }),
  ])

  if (courses.status === 'fulfilled') {
    const payload = courses.value?.data || {}
    const items = payload.items || []
    courseTotal.value = payload.total ?? items.length
    approvedCourseCount.value = items.filter((item) => item.status === 'approved').length
    studentSeatCount.value = items.reduce(
      (sum, item) => sum + (item.student_count || 0),
      0,
    )
    recentCourses.value = items.slice(0, 5)
  }
  if (recent.status === 'fulfilled') {
    recentMaterials.value = recent.value?.data?.items || []
  }
  if (pending.status === 'fulfilled') {
    pendingMaterialCount.value = pending.value?.data?.total ?? 0
  }
  if (indexed.status === 'fulfilled') {
    indexedMaterialCount.value = indexed.value?.data?.total ?? 0
  }
  if (failed.status === 'fulfilled') {
    failedMaterialCount.value = failed.value?.data?.total ?? 0
  }

  if (
    [courses, recent, pending, indexed, failed].some((result) => result.status === 'rejected')
  ) {
    ElMessage.error('教学工作台数据加载不完整，请稍后重试')
  }
  loading.value = false
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="em-page teacher-home">
    <section class="hero em-card">
      <div>
        <span class="em-eyebrow">TEACHER WORKSPACE</span>
        <h1>教学工作台</h1>
        <p>管理课程与资料，让教学内容持续迭代。</p>
      </div>
      <div class="hero-actions">
        <router-link to="/teacher/courses">
          <el-button type="primary" size="large">
            <el-icon><Plus /></el-icon>
            创建课程
          </el-button>
        </router-link>
        <router-link to="/teacher/materials">
          <el-button size="large" plain>上传资料</el-button>
        </router-link>
      </div>
    </section>

    <section class="stat-grid">
      <article v-for="item in stats" :key="item.label" class="stat-card em-card">
        <div class="stat-icon" :class="`tone-${item.tone}`">
          <el-icon><component :is="item.icon" /></el-icon>
        </div>
        <div class="stat-body">
          <span>{{ item.label }}</span>
          <strong>{{ item.value }}</strong>
          <small>{{ item.hint }}</small>
        </div>
      </article>
    </section>

    <section class="action-grid">
      <router-link v-for="item in actions" :key="item.title" :to="item.path" class="action-card em-card">
        <div class="action-icon"><el-icon><component :is="item.icon" /></el-icon></div>
        <div>
          <h3>{{ item.title }}</h3>
          <p>{{ item.text }}</p>
        </div>
        <el-icon class="action-arrow"><ArrowRight /></el-icon>
      </router-link>
    </section>

    <section class="recent em-card">
      <div class="section-head">
        <div>
          <span class="em-eyebrow">RECENT ACTIVITY</span>
          <h2>最近动态</h2>
        </div>
        <span class="section-note">课程与资料</span>
      </div>

      <div v-if="activities.length" class="activity-list">
        <router-link
          v-for="item in activities"
          :key="item.key"
          :to="item.to"
          class="activity-item"
        >
          <div class="activity-main">
            <strong>{{ item.title }}</strong>
            <small>{{ item.meta }} · {{ formatDateTime(item.time) }}</small>
          </div>
          <el-tag size="small" :type="item.tagType" effect="light">{{ item.tag }}</el-tag>
        </router-link>
      </div>
      <el-empty
        v-else
        description="暂无教学动态，创建课程或上传资料后会显示在这里。"
        :image-size="86"
      />
    </section>
  </div>
</template>

<style scoped>
.teacher-home {
  display: grid;
  gap: 22px;
}

.hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 32px 36px;
  background:
    radial-gradient(circle at 92% 10%, rgba(34, 197, 94, 0.1), transparent 34%),
    linear-gradient(135deg, #ffffff, #f4fbf7);
}

.hero h1 {
  margin-top: 8px;
  font-size: 32px;
  font-weight: 760;
  letter-spacing: -0.035em;
}

.hero p {
  margin-top: 8px;
  color: var(--em-text-secondary);
}

.hero-actions {
  display: flex;
  gap: 12px;
  flex: 0 0 auto;
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 20px;
}

.stat-icon {
  display: grid;
  width: 48px;
  height: 48px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 14px;
  font-size: 22px;
}

.tone-blue { background: #e8f2ff; color: #1677ff; }
.tone-orange { background: #fff5e6; color: #ea8a0a; }
.tone-green { background: #e9fbf1; color: #16a34a; }
.tone-purple { background: #f1ecff; color: #7c5cff; }

.stat-body {
  display: flex;
  min-width: 0;
  flex-direction: column;
  line-height: 1.3;
}

.stat-body span { color: var(--em-text-secondary); font-size: 12px; }
.stat-body strong { margin-top: 2px; font-size: 24px; font-weight: 750; }
.stat-body small { color: var(--em-text-muted); font-size: 11px; }

.action-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.action-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 22px;
  transition: transform 0.16s ease, box-shadow 0.16s ease;
}

.action-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--em-shadow-float);
}

.action-icon {
  display: grid;
  width: 50px;
  height: 50px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 15px;
  background: var(--em-primary-soft);
  color: var(--em-primary);
  font-size: 22px;
}

.action-card h3 {
  font-size: 16px;
}

.action-card p {
  margin-top: 4px;
  color: var(--em-text-secondary);
  font-size: 12px;
}

.action-arrow {
  margin-left: auto;
  color: var(--em-text-muted);
}

.recent {
  padding: 24px 26px;
}

.section-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
}

.section-head h2 {
  margin-top: 4px;
  font-size: 19px;
}

.section-note {
  padding: 4px 10px;
  border-radius: 999px;
  background: #f1f6fd;
  color: #6b7a90;
  font-size: 11px;
}

.activity-list {
  display: grid;
  gap: 10px;
  margin-top: 18px;
}

.activity-item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 13px 14px;
  border-radius: 13px;
  background: #f8faff;
  color: inherit;
  transition: background 0.2s ease;
}

.activity-item:hover {
  background: #eef5ff;
}

.activity-main {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
  gap: 2px;
}

.activity-main strong {
  overflow: hidden;
  font-size: 14px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.activity-main small {
  overflow: hidden;
  color: var(--em-text-muted);
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

@media (max-width: 1180px) {
  .stat-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .action-grid { grid-template-columns: 1fr; }
}

@media (max-width: 760px) {
  .hero { flex-direction: column; align-items: flex-start; }
  .stat-grid { grid-template-columns: 1fr; }
}
</style>
