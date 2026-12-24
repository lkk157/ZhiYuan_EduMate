<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, EditPen, Plus, Search } from '@element-plus/icons-vue'

import { getCourse, listCourses } from '@/api/course'
import {
  createExercise,
  deleteExercise,
  listExercises,
  updateExercise,
} from '@/api/exercise'
import {
  EXERCISE_TYPE_OPTIONS,
  MAX_OPTIONS,
  exerciseTypeLabel,
  exerciseTypeType,
  optionKey,
  parseKeywords,
} from '@/utils/exercise'
import { formatDateTime } from '@/utils/format'

const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const courses = ref([])

const filters = reactive({ courseId: '', chapterId: '', type: '', keyword: '' })
const filterChapters = ref([])

const dialogVisible = ref(false)
const dialogMode = ref('create')
const editing = ref(null)
const saving = ref(false)
const formRef = ref()
const formChapters = ref([])

const form = reactive({
  courseId: '',
  chapterId: '',
  knowledgeId: '',
  type: 'single',
  stem: '',
  options: ['', ''],
  correctSingle: 'A',
  correctMultiple: [],
  correctJudge: 'true',
  referenceAnswer: '',
  keywordsInput: '',
  analysis: '',
  difficulty: 3,
})

const formRules = {
  courseId: [{ required: true, message: '请选择所属课程', trigger: 'change' }],
  stem: [
    { required: true, message: '请输入题干', trigger: 'blur' },
    { min: 2, max: 2000, message: '题干长度为 2-2000 个字符', trigger: 'blur' },
  ],
  type: [{ required: true, message: '请选择题型', trigger: 'change' }],
}

const isChoiceType = computed(() => ['single', 'multiple'].includes(form.type))
const formKnowledges = computed(() => {
  const chapter = formChapters.value.find((item) => String(item.id) === String(form.chapterId))
  return chapter?.knowledges || []
})
const optionKeys = computed(() => form.options.map((_, index) => optionKey(index)))
const difficultyOptions = [1, 2, 3, 4, 5]

async function loadCourses() {
  try {
    const body = await listCourses({ page: 1, page_size: 100 })
    courses.value = body?.data?.items || []
  } catch (error) {
    ElMessage.error(error?.message || '加载课程失败')
  }
}

async function loadChapters(courseId) {
  if (!courseId) return []
  try {
    const body = await getCourse(courseId)
    return body?.data?.chapters || []
  } catch (error) {
    ElMessage.error(error?.message || '加载章节失败')
    return []
  }
}

async function load() {
  loading.value = true
  try {
    const body = await listExercises({
      page: page.value,
      page_size: pageSize.value,
      course_id: filters.courseId || undefined,
      chapter_id: filters.chapterId || undefined,
      type: filters.type || undefined,
      keyword: filters.keyword.trim() || undefined,
    })
    items.value = body?.data?.items || []
    total.value = body?.data?.total || 0
  } catch (error) {
    ElMessage.error(error?.message || '加载习题失败')
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

async function onFilterCourseChange() {
  filters.chapterId = ''
  filterChapters.value = await loadChapters(filters.courseId)
  search()
}

function onFilterTypeChange() {
  search()
}

function resetForm(values = {}) {
  Object.assign(form, {
    courseId: '',
    chapterId: '',
    knowledgeId: '',
    type: 'single',
    stem: '',
    options: ['', ''],
    correctSingle: 'A',
    correctMultiple: [],
    correctJudge: 'true',
    referenceAnswer: '',
    keywordsInput: '',
    analysis: '',
    difficulty: 3,
    ...values,
  })
}

async function openCreate() {
  if (!courses.value.length) {
    ElMessage.warning('请先创建课程，再添加习题')
    return
  }
  dialogMode.value = 'create'
  editing.value = null
  const defaultCourseId = filters.courseId || String(courses.value[0].id)
  resetForm({ courseId: defaultCourseId })
  formChapters.value = await loadChapters(defaultCourseId)
  dialogVisible.value = true
}

async function openEdit(item) {
  dialogMode.value = 'edit'
  editing.value = item
  resetForm({
    courseId: String(item.course_id),
    chapterId: item.chapter_id ? String(item.chapter_id) : '',
    knowledgeId: item.knowledge_id ? String(item.knowledge_id) : '',
    type: item.type,
    stem: item.stem,
    options:
      item.type === 'single' || item.type === 'multiple'
        ? item.options.map((option) => option.text)
        : ['', ''],
    correctSingle: item.type === 'single' ? item.correct_answer : 'A',
    correctMultiple: item.type === 'multiple' ? [...item.correct_answer] : [],
    correctJudge: item.type === 'judge' ? item.correct_answer : 'true',
    referenceAnswer: item.type === 'short' ? item.correct_answer : '',
    keywordsInput: item.type === 'short' ? (item.keywords || []).join('，') : '',
    analysis: item.analysis || '',
    difficulty: item.difficulty || 3,
  })
  formChapters.value = await loadChapters(item.course_id)
  dialogVisible.value = true
}

async function onFormCourseChange() {
  form.chapterId = ''
  form.knowledgeId = ''
  formChapters.value = await loadChapters(form.courseId)
}

function onFormChapterChange() {
  form.knowledgeId = ''
}

function onFormTypeChange() {
  form.correctSingle = 'A'
  form.correctMultiple = []
  form.correctJudge = 'true'
  form.referenceAnswer = ''
  form.keywordsInput = ''
  if (['single', 'multiple'].includes(form.type) && form.options.length < 2) {
    form.options = ['', '']
  }
}

function addOption() {
  if (form.options.length >= MAX_OPTIONS) {
    ElMessage.warning(`最多支持 ${MAX_OPTIONS} 个选项`)
    return
  }
  form.options.push('')
}

function removeOption(index) {
  if (form.options.length <= 2) {
    ElMessage.warning('至少保留 2 个选项')
    return
  }
  const remap = (key) => {
    if (!key) return ''
    const oldIndex = key.charCodeAt(0) - 65
    if (Number.isNaN(oldIndex) || oldIndex < 0) return key
    if (oldIndex === index) return ''
    return optionKey(oldIndex > index ? oldIndex - 1 : oldIndex)
  }
  form.options.splice(index, 1)
  form.correctSingle = remap(form.correctSingle) || optionKey(0)
  form.correctMultiple = form.correctMultiple.map(remap).filter(Boolean)
}

function buildPayload() {
  const payload = {
    chapter_id: form.chapterId ? Number(form.chapterId) : null,
    knowledge_id: form.knowledgeId ? Number(form.knowledgeId) : null,
    type: form.type,
    stem: form.stem.trim(),
    analysis: form.analysis.trim() || null,
    difficulty: form.difficulty,
  }
  if (form.type === 'single' || form.type === 'multiple') {
    payload.options = form.options.map((text, index) => ({
      key: optionKey(index),
      text: text.trim(),
    }))
    payload.keywords = null
    payload.correct_answer =
      form.type === 'single' ? form.correctSingle : [...form.correctMultiple].sort()
  } else if (form.type === 'judge') {
    payload.options = null
    payload.keywords = null
    payload.correct_answer = form.correctJudge
  } else {
    payload.options = null
    payload.keywords = parseKeywords(form.keywordsInput)
    payload.correct_answer = form.referenceAnswer.trim()
  }
  if (dialogMode.value === 'create') {
    payload.course_id = Number(form.courseId)
  }
  return payload
}

function validateTypeFields() {
  if (form.type === 'single' || form.type === 'multiple') {
    if (form.options.some((text) => !text.trim())) {
      ElMessage.warning('请填写完整的选项内容')
      return false
    }
    if (form.type === 'single' && !form.correctSingle) {
      ElMessage.warning('请选择正确答案')
      return false
    }
    if (form.type === 'multiple' && !form.correctMultiple.length) {
      ElMessage.warning('请至少选择一个正确答案')
      return false
    }
  } else if (form.type === 'short') {
    if (!form.referenceAnswer.trim()) {
      ElMessage.warning('请填写参考答案')
      return false
    }
    if (!parseKeywords(form.keywordsInput).length) {
      ElMessage.warning('请至少填写一个判分关键词')
      return false
    }
  }
  return true
}

async function saveExercise() {
  try {
    await formRef.value?.validate()
  } catch {
    return
  }
  if (!validateTypeFields()) return
  saving.value = true
  try {
    const payload = buildPayload()
    if (dialogMode.value === 'create') {
      await createExercise(payload)
      ElMessage.success('习题已添加到题库')
    } else {
      await updateExercise(editing.value.id, payload)
      ElMessage.success('习题已更新')
    }
    dialogVisible.value = false
    await load()
  } catch (error) {
    ElMessage.error(error?.message || '保存习题失败')
  } finally {
    saving.value = false
  }
}

async function removeExercise(item) {
  try {
    await ElMessageBox.confirm(
      `确定删除该习题吗？删除后不再向学生展示，已有答题记录仍会保留。\n「${item.stem.slice(0, 30)}」`,
      '删除习题',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await deleteExercise(item.id)
    ElMessage.success('习题已删除')
    if (items.value.length === 1 && page.value > 1) {
      page.value -= 1
    }
    await load()
  } catch (error) {
    ElMessage.error(error?.message || '删除习题失败')
  }
}

function courseTitle(item) {
  return item?.course_title || '未关联课程'
}

function locationText(item) {
  const parts = [courseTitle(item)]
  if (item.chapter_title) parts.push(item.chapter_title)
  if (item.knowledge_title) parts.push(item.knowledge_title)
  return parts.join(' · ')
}

onMounted(async () => {
  await loadCourses()
  await load()
})
</script>

<template>
  <div class="em-page teacher-exercises">
    <div class="em-page-header">
      <div>
        <span class="em-eyebrow">EXERCISE BANK</span>
        <h1>题库管理</h1>
        <p>为课程维护单选、多选、判断与简答题，学生提交后系统自动判分并生成解析。</p>
      </div>
      <el-button type="primary" size="large" :icon="Plus" @click="openCreate">
        新建习题
      </el-button>
    </div>

    <section class="toolbar em-card">
      <div class="toolbar-left">
        <el-select
          v-model="filters.courseId"
          placeholder="全部课程"
          clearable
          class="course-select"
          @change="onFilterCourseChange"
        >
          <el-option
            v-for="course in courses"
            :key="course.id"
            :label="course.title"
            :value="String(course.id)"
          />
        </el-select>
        <el-select
          v-model="filters.chapterId"
          placeholder="全部章节"
          clearable
          :disabled="!filters.courseId"
          class="chapter-select"
          @change="search"
        >
          <el-option
            v-for="chapter in filterChapters"
            :key="chapter.id"
            :label="chapter.title"
            :value="String(chapter.id)"
          />
        </el-select>
        <el-select
          v-model="filters.type"
          placeholder="全部题型"
          clearable
          class="type-select"
          @change="onFilterTypeChange"
        >
          <el-option
            v-for="option in EXERCISE_TYPE_OPTIONS"
            :key="option.value"
            :label="option.label"
            :value="option.value"
          />
        </el-select>
        <el-input
          v-model="filters.keyword"
          placeholder="搜索题干"
          clearable
          class="keyword-input"
          :prefix-icon="Search"
          @keyup.enter="search"
          @clear="search"
        />
        <el-button :icon="Search" @click="search">搜索</el-button>
      </div>
      <span class="toolbar-count">共 {{ total }} 道习题</span>
    </section>

    <section class="table-card em-card">
      <el-table v-loading="loading" :data="items" row-key="id">
        <el-table-column label="题干" min-width="320">
          <template #default="{ row }">
            <div class="stem-cell">
              <strong>{{ row.stem }}</strong>
              <small>{{ locationText(row) }}</small>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="题型" width="100">
          <template #default="{ row }">
            <el-tag :type="exerciseTypeType(row.type)" effect="light" round>
              {{ exerciseTypeLabel(row.type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="难度" width="90" align="center">
          <template #default="{ row }">
            <span class="difficulty-chip">难度 {{ row.difficulty }}</span>
          </template>
        </el-table-column>
        <el-table-column label="更新时间" width="180">
          <template #default="{ row }">
            <span class="time-cell">{{ formatDateTime(row.updated_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="170" fixed="right">
          <template #default="{ row }">
            <el-button size="small" :icon="EditPen" @click="openEdit(row)">编辑</el-button>
            <el-button
              size="small"
              type="danger"
              plain
              :icon="Delete"
              @click="removeExercise(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="还没有习题，点击右上角「新建习题」开始建设题库。" />
        </template>
      </el-table>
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

    <el-dialog
      v-model="dialogVisible"
      :title="dialogMode === 'create' ? '新建习题' : '编辑习题'"
      width="720px"
      top="6vh"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="formRules" label-position="top">
        <div class="form-row">
          <el-form-item label="所属课程" prop="courseId" class="form-col">
            <el-select
              v-model="form.courseId"
              :disabled="dialogMode === 'edit'"
              placeholder="选择课程"
              class="full-width"
              @change="onFormCourseChange"
            >
              <el-option
                v-for="course in courses"
                :key="course.id"
                :label="course.title"
                :value="String(course.id)"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="题型" prop="type" class="form-col">
            <el-select v-model="form.type" class="full-width" @change="onFormTypeChange">
              <el-option
                v-for="option in EXERCISE_TYPE_OPTIONS"
                :key="option.value"
                :label="option.label"
                :value="option.value"
              />
            </el-select>
          </el-form-item>
        </div>

        <div class="form-row">
          <el-form-item label="关联章节（可选）" class="form-col">
            <el-select
              v-model="form.chapterId"
              placeholder="选择章节"
              clearable
              class="full-width"
              :disabled="!form.courseId"
              @change="onFormChapterChange"
            >
              <el-option
                v-for="chapter in formChapters"
                :key="chapter.id"
                :label="chapter.title"
                :value="String(chapter.id)"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="关联知识点（可选）" class="form-col">
            <el-select
              v-model="form.knowledgeId"
              placeholder="选择知识点"
              clearable
              class="full-width"
              :disabled="!form.chapterId"
            >
              <el-option
                v-for="knowledge in formKnowledges"
                :key="knowledge.id"
                :label="knowledge.name"
                :value="String(knowledge.id)"
              />
            </el-select>
          </el-form-item>
        </div>

        <el-form-item label="题干" prop="stem">
          <el-input
            v-model="form.stem"
            type="textarea"
            :rows="3"
            maxlength="2000"
            show-word-limit
            placeholder="请输入题目内容"
          />
        </el-form-item>

        <template v-if="isChoiceType">
          <el-form-item label="选项">
            <div class="option-editor">
              <div v-for="(_, index) in form.options" :key="index" class="option-row">
                <span class="option-key">{{ optionKey(index) }}</span>
                <el-input
                  v-model="form.options[index]"
                  :placeholder="`选项 ${optionKey(index)} 内容`"
                  maxlength="500"
                />
                <el-button
                  :icon="Delete"
                  circle
                  plain
                  :disabled="form.options.length <= 2"
                  @click="removeOption(index)"
                />
              </div>
              <el-button
                :icon="Plus"
                plain
                :disabled="form.options.length >= MAX_OPTIONS"
                @click="addOption"
              >
                添加选项
              </el-button>
            </div>
          </el-form-item>

          <el-form-item v-if="form.type === 'single'" label="正确答案">
            <el-radio-group v-model="form.correctSingle">
              <el-radio v-for="key in optionKeys" :key="key" :value="key">
                {{ key }}
              </el-radio>
            </el-radio-group>
          </el-form-item>

          <el-form-item v-else label="正确答案（可多选）">
            <el-checkbox-group v-model="form.correctMultiple">
              <el-checkbox v-for="key in optionKeys" :key="key" :value="key">
                {{ key }}
              </el-checkbox>
            </el-checkbox-group>
          </el-form-item>
        </template>

        <template v-if="form.type === 'judge'">
          <el-form-item label="正确答案">
            <el-radio-group v-model="form.correctJudge">
              <el-radio value="true">正确</el-radio>
              <el-radio value="false">错误</el-radio>
            </el-radio-group>
          </el-form-item>
        </template>

        <template v-if="form.type === 'short'">
          <el-form-item label="参考答案">
            <el-input
              v-model="form.referenceAnswer"
              type="textarea"
              :rows="2"
              maxlength="2000"
              show-word-limit
              placeholder="用于学生作答后对照查看"
            />
          </el-form-item>
          <el-form-item label="判分关键词">
            <el-input
              v-model="form.keywordsInput"
              placeholder="用逗号分隔，例如：标签，训练，评估；学生答案命中 60% 以上判为正确"
            />
          </el-form-item>
        </template>

        <div class="form-row">
          <el-form-item label="难度" class="form-col narrow">
            <el-select v-model="form.difficulty" class="full-width">
              <el-option
                v-for="level in difficultyOptions"
                :key="level"
                :label="`难度 ${level}`"
                :value="level"
              />
            </el-select>
          </el-form-item>
        </div>

        <el-form-item label="答案解析（可选）">
          <el-input
            v-model="form.analysis"
            type="textarea"
            :rows="3"
            maxlength="2000"
            show-word-limit
            placeholder="学生提交后展示的解题思路与知识点说明"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveExercise">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.teacher-exercises {
  display: grid;
  gap: 18px;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 20px;
}

.toolbar-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.course-select {
  width: 190px;
}

.chapter-select {
  width: 160px;
}

.type-select {
  width: 130px;
}

.keyword-input {
  width: 220px;
}

.toolbar-count {
  flex: 0 0 auto;
  color: var(--em-text-secondary);
  font-size: 13px;
}

.table-card {
  padding: 10px 16px 16px;
  overflow: hidden;
}

.stem-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 4px 0;
}

.stem-cell strong {
  color: var(--em-text);
  font-size: 14px;
  font-weight: 600;
  line-height: 1.45;
}

.stem-cell small {
  color: var(--em-text-muted);
  font-size: 12px;
}

.difficulty-chip {
  color: var(--em-text-secondary);
  font-size: 12px;
}

.time-cell {
  color: var(--em-text-secondary);
  font-size: 12px;
}

.form-row {
  display: flex;
  gap: 14px;
}

.form-col {
  flex: 1;
  min-width: 0;
}

.form-col.narrow {
  max-width: 180px;
}

.full-width {
  width: 100%;
}

.option-editor {
  display: grid;
  gap: 10px;
  width: 100%;
}

.option-row {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
}

.option-key {
  display: grid;
  width: 30px;
  height: 30px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 9px;
  background: var(--em-primary-soft);
  color: var(--em-primary);
  font-size: 12px;
  font-weight: 700;
}

.pagination-row {
  display: flex;
  justify-content: center;
}

@media (max-width: 1180px) {
  .toolbar {
    flex-direction: column;
    align-items: flex-start;
  }

  .course-select,
  .chapter-select,
  .type-select {
    width: 160px;
  }

  .keyword-input {
    width: 200px;
  }
}

@media (max-width: 760px) {
  .form-row {
    flex-direction: column;
    gap: 0;
  }

  .form-col.narrow {
    max-width: none;
  }
}
</style>
