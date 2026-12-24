<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowLeft,
  Delete,
  Download,
  EditPen,
  Plus,
  Search,
  UploadFilled,
} from '@element-plus/icons-vue'

import { getCourse } from '@/api/course'
import {
  createExercise,
  deleteExercise,
  downloadExerciseTemplate,
  importExercises,
  listExercises,
  previewExerciseImport,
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

const route = useRoute()
const courseId = String(route.params.courseId || '')

const loading = ref(false)
const courseTitle = ref('')
const courseChapters = ref([])
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)

const filters = reactive({ chapterId: '', type: '', keyword: '' })

const dialogVisible = ref(false)
const dialogMode = ref('create')
const editing = ref(null)
const saving = ref(false)
const formRef = ref()

const form = reactive({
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
  stem: [
    { required: true, message: '请输入题干', trigger: 'blur' },
    { min: 2, max: 2000, message: '题干长度为 2-2000 个字符', trigger: 'blur' },
  ],
  type: [{ required: true, message: '请选择题型', trigger: 'change' }],
}

const importVisible = ref(false)
const importFile = ref(null)
const importChapterId = ref('')
const importKnowledgeId = ref('')
const importStep = ref('upload')
const importPreview = ref(null)
const importResult = ref(null)
const previewing = ref(false)
const importing = ref(false)
const downloadingTemplate = ref(false)

const isChoiceType = computed(() => ['single', 'multiple'].includes(form.type))
const formKnowledges = computed(() => {
  const chapter = courseChapters.value.find(
    (item) => String(item.id) === String(form.chapterId),
  )
  return chapter?.knowledges || []
})
const optionKeys = computed(() => form.options.map((_, index) => optionKey(index)))
const difficultyOptions = [1, 2, 3, 4, 5]

const importKnowledges = computed(() => {
  const chapter = courseChapters.value.find(
    (item) => String(item.id) === String(importChapterId.value),
  )
  return chapter?.knowledges || []
})
const importOkCount = computed(() => importPreview.value?.summary?.ok || 0)

const IMPORT_STATUS_META = {
  ok: { label: '可导入', type: 'success' },
  duplicate: { label: '重复', type: 'warning' },
  error: { label: '需修正', type: 'danger' },
  imported: { label: '已导入', type: 'success' },
  skipped: { label: '已跳过', type: 'warning' },
  failed: { label: '失败', type: 'danger' },
}

async function loadCourse() {
  try {
    const body = await getCourse(courseId)
    courseTitle.value = body?.data?.title || ''
    courseChapters.value = body?.data?.chapters || []
  } catch (error) {
    ElMessage.error(error?.message || '加载课程失败')
  }
}

async function load() {
  loading.value = true
  try {
    const body = await listExercises({
      page: page.value,
      page_size: pageSize.value,
      course_id: courseId,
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

function resetForm(values = {}) {
  Object.assign(form, {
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

function openCreate() {
  dialogMode.value = 'create'
  editing.value = null
  resetForm({ chapterId: filters.chapterId || '' })
  dialogVisible.value = true
}

function openEdit(item) {
  dialogMode.value = 'edit'
  editing.value = item
  resetForm({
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
  dialogVisible.value = true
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
    payload.course_id = Number(courseId)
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
  } else if (form.type === 'short' && !form.referenceAnswer.trim()) {
    ElMessage.warning('请填写参考答案')
    return false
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

function locationText(item) {
  const parts = []
  if (item.chapter_title) parts.push(item.chapter_title)
  if (item.knowledge_title) parts.push(item.knowledge_title)
  return parts.length ? parts.join(' · ') : '未关联章节'
}

function formatImportAnswer(item) {
  if (!item) return '—'
  const answer = item.correct_answer
  if (Array.isArray(answer)) return answer.join('、')
  if (item.type === 'judge') {
    if (answer === 'true') return '正确'
    if (answer === 'false') return '错误'
  }
  return answer ?? '—'
}

function resetImport() {
  importFile.value = null
  importChapterId.value = ''
  importKnowledgeId.value = ''
  importStep.value = 'upload'
  importPreview.value = null
  importResult.value = null
}

function openImport() {
  resetImport()
  importVisible.value = true
}

function onImportFileChange(uploadFile) {
  const raw = uploadFile?.raw
  if (!raw) return
  const name = String(raw.name || '').toLowerCase()
  if (!name.endsWith('.docx')) {
    ElMessage.warning('仅支持 .docx 格式的 Word 文档（不支持旧版 .doc）')
    importFile.value = null
    return
  }
  if (raw.size > 5 * 1024 * 1024) {
    ElMessage.warning('Word 文档大小不能超过 5MB')
    importFile.value = null
    return
  }
  importFile.value = raw
  importStep.value = 'upload'
  importPreview.value = null
  importResult.value = null
}

function buildImportFormData() {
  const formData = new FormData()
  formData.append('file', importFile.value)
  formData.append('course_id', String(courseId))
  if (importChapterId.value) formData.append('chapter_id', String(importChapterId.value))
  if (importKnowledgeId.value) formData.append('knowledge_id', String(importKnowledgeId.value))
  return formData
}

async function previewImport() {
  if (!importFile.value) {
    ElMessage.warning('请先选择要导入的 Word 文档')
    return
  }
  previewing.value = true
  try {
    const body = await previewExerciseImport(buildImportFormData())
    importPreview.value = body?.data || { items: [], summary: {} }
    importStep.value = 'preview'
  } catch (error) {
    ElMessage.error(error?.message || '解析 Word 文档失败')
  } finally {
    previewing.value = false
  }
}

async function confirmImport() {
  if (!importOkCount.value) {
    ElMessage.warning('没有可导入的题目')
    return
  }
  importing.value = true
  try {
    const body = await importExercises(buildImportFormData())
    importResult.value = body?.data || { imported: 0, skipped: 0, failed: 0, items: [] }
    importStep.value = 'done'
    ElMessage.success(body?.message || `已导入 ${importResult.value.imported} 道题`)
    await load()
  } catch (error) {
    ElMessage.error(error?.message || '导入习题失败')
  } finally {
    importing.value = false
  }
}

async function downloadTemplate() {
  downloadingTemplate.value = true
  try {
    const blob = await downloadExerciseTemplate()
    const url = URL.createObjectURL(blob instanceof Blob ? blob : new Blob([blob]))
    const link = document.createElement('a')
    link.href = url
    link.download = 'edumate_exercise_template.docx'
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  } catch (error) {
    ElMessage.error(error?.message || '下载模板失败')
  } finally {
    downloadingTemplate.value = false
  }
}

onMounted(async () => {
  await loadCourse()
  await load()
})
</script>

<template>
  <div class="em-page teacher-exercises">
    <div class="em-page-header">
      <div>
        <router-link to="/teacher/exercises" class="back-link">
          <el-icon><ArrowLeft /></el-icon>
          返回题库课程
        </router-link>
        <span class="em-eyebrow">EXERCISE BANK</span>
        <h1>{{ courseTitle || '课程题库' }}</h1>
        <p>为当前课程维护单选、多选、判断与简答题，或通过 Word 文档批量导入并自动识别题目。</p>
      </div>
      <div class="header-actions">
        <el-button :icon="Download" :loading="downloadingTemplate" @click="downloadTemplate">
          下载导入模板
        </el-button>
        <el-button :icon="UploadFilled" @click="openImport">导入 Word 题库</el-button>
        <el-button type="primary" :icon="Plus" @click="openCreate">新建习题</el-button>
      </div>
    </div>

    <section class="toolbar em-card">
      <div class="toolbar-left">
        <el-select
          v-model="filters.chapterId"
          placeholder="全部章节"
          clearable
          class="chapter-select"
          @change="search"
        >
          <el-option
            v-for="chapter in courseChapters"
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
          @change="search"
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
          <el-empty
            description="当前课程还没有习题，点击右上角「新建习题」或「导入 Word 题库」开始建设题库。"
          />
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

        <div class="form-row">
          <el-form-item label="关联章节（可选）" class="form-col">
            <el-select
              v-model="form.chapterId"
              placeholder="选择章节"
              clearable
              class="full-width"
              @change="onFormChapterChange"
            >
              <el-option
                v-for="chapter in courseChapters"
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
          <el-form-item label="判分关键词（可选）">
            <el-input
              v-model="form.keywordsInput"
              placeholder="用逗号分隔，例如：标签，训练，评估；留空时按本地模型或参考答案相似度判分"
            />
          </el-form-item>
        </template>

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

    <el-dialog
      v-model="importVisible"
      title="导入 Word 题库"
      width="820px"
      top="6vh"
      destroy-on-close
    >
      <div v-if="importStep === 'upload'">
        <div class="import-guide">
          <p>仅支持 <strong>.docx</strong> 格式的 Word 文档（单文件 ≤ 5MB，单次 ≤ 200 道题）。</p>
          <p>
            按模板为每题编号并写“答案：”行，题型可标注（单选/多选/判断/简答）也可省略；
            简答题可不写关键词，导入时自动尝试由本地模型提取，未提取到时作答按模型语义或参考答案相似度判分。
          </p>
        </div>

        <div class="import-form">
          <div class="import-row">
            <span class="import-label">Word 文档</span>
            <el-upload
              :auto-upload="false"
              :show-file-list="false"
              accept=".docx"
              :on-change="onImportFileChange"
            >
              <el-button :icon="UploadFilled">选择 .docx 文件</el-button>
            </el-upload>
            <span v-if="importFile" class="picked-file">{{ importFile.name }}</span>
            <span v-else class="picked-hint">尚未选择文件</span>
          </div>

          <div class="form-row">
            <el-form-item label="默认关联章节（可选）" class="form-col">
              <el-select
                v-model="importChapterId"
                placeholder="选择章节"
                clearable
                class="full-width"
                @change="importKnowledgeId = ''"
              >
                <el-option
                  v-for="chapter in courseChapters"
                  :key="chapter.id"
                  :label="chapter.title"
                  :value="String(chapter.id)"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="默认关联知识点（可选）" class="form-col">
              <el-select
                v-model="importKnowledgeId"
                placeholder="选择知识点"
                clearable
                class="full-width"
                :disabled="!importChapterId"
              >
                <el-option
                  v-for="knowledge in importKnowledges"
                  :key="knowledge.id"
                  :label="knowledge.name"
                  :value="String(knowledge.id)"
                />
              </el-select>
            </el-form-item>
          </div>
          <p class="import-tip">
            需要标准格式？先点击右上角<strong>「下载导入模板」</strong>，在模板中填写题目后上传。
          </p>
        </div>
      </div>

      <div v-else-if="importStep === 'preview'">
        <div class="preview-summary">
          <span>共识别 <strong>{{ importPreview?.summary?.total ?? 0 }}</strong> 道题</span>
          <el-tag type="success" effect="light" round>
            可导入 {{ importPreview?.summary?.ok ?? 0 }}
          </el-tag>
          <el-tag type="warning" effect="light" round>
            重复 {{ importPreview?.summary?.duplicate ?? 0 }}
          </el-tag>
          <el-tag type="danger" effect="light" round>
            需修正 {{ importPreview?.summary?.error ?? 0 }}
          </el-tag>
          <span v-if="importPreview?.llm_enabled" class="preview-note">
            缺少关键词的简答题将在导入时由本地模型自动提取关键词
          </span>
        </div>

        <el-table :data="importPreview?.items || []" max-height="420" row-key="index" size="small">
          <el-table-column prop="index" label="#" width="52" />
          <el-table-column label="题型" width="84">
            <template #default="{ row }">
              <el-tag size="small" :type="exerciseTypeType(row.type)" effect="light">
                {{ exerciseTypeLabel(row.type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="识别内容" min-width="300">
            <template #default="{ row }">
              <div class="preview-stem">{{ row.stem || '（未识别到题干）' }}</div>
              <div v-if="row.options?.length" class="preview-options">
                {{ row.options.map((item) => `${item.key}. ${item.text}`).join('　') }}
              </div>
              <div class="preview-answer">答案：{{ formatImportAnswer(row) }}</div>
              <div v-if="row.keywords?.length" class="preview-keywords">
                关键词：{{ row.keywords.join('、') }}
              </div>
              <div v-if="row.errors?.length" class="preview-errors">
                {{ row.errors.join('；') }}
              </div>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="110">
            <template #default="{ row }">
              <el-tag
                size="small"
                :type="IMPORT_STATUS_META[row.status]?.type || 'info'"
                effect="light"
                round
              >
                {{ IMPORT_STATUS_META[row.status]?.label || row.status }}
              </el-tag>
              <div v-if="row.keywords_auto" class="auto-keywords">导入时提取关键词</div>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div v-else>
        <div class="done-summary">
          <div class="done-card ok">
            <strong>{{ importResult?.imported ?? 0 }}</strong>
            <span>成功导入</span>
          </div>
          <div class="done-card skip">
            <strong>{{ importResult?.skipped ?? 0 }}</strong>
            <span>重复跳过</span>
          </div>
          <div class="done-card fail">
            <strong>{{ importResult?.failed ?? 0 }}</strong>
            <span>导入失败</span>
          </div>
          <div v-if="importResult?.llm_keywords" class="done-card llm">
            <strong>{{ importResult.llm_keywords }}</strong>
            <span>模型提取关键词</span>
          </div>
        </div>

        <el-table :data="importResult?.items || []" max-height="360" row-key="index" size="small">
          <el-table-column prop="index" label="#" width="52" />
          <el-table-column label="题型" width="84">
            <template #default="{ row }">
              <el-tag size="small" :type="exerciseTypeType(row.type)" effect="light">
                {{ exerciseTypeLabel(row.type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="题目" min-width="280">
            <template #default="{ row }">
              <div class="preview-stem">{{ row.stem }}</div>
              <div v-if="row.message" class="preview-note">{{ row.message }}</div>
            </template>
          </el-table-column>
          <el-table-column label="结果" width="96">
            <template #default="{ row }">
              <el-tag
                size="small"
                :type="IMPORT_STATUS_META[row.status]?.type || 'info'"
                effect="light"
                round
              >
                {{ IMPORT_STATUS_META[row.status]?.label || row.status }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <template #footer>
        <el-button v-if="importStep === 'upload'" @click="importVisible = false">
          取消
        </el-button>
        <el-button
          v-if="importStep === 'upload'"
          type="primary"
          :loading="previewing"
          @click="previewImport"
        >
          解析预览
        </el-button>
        <el-button v-if="importStep === 'preview'" @click="importStep = 'upload'">
          返回修改
        </el-button>
        <el-button
          v-if="importStep === 'preview'"
          type="primary"
          :disabled="!importOkCount"
          :loading="importing"
          @click="confirmImport"
        >
          确认导入 {{ importOkCount }} 道题
        </el-button>
        <el-button v-if="importStep === 'done'" @click="resetImport">继续导入</el-button>
        <el-button
          v-if="importStep === 'done'"
          type="primary"
          @click="importVisible = false"
        >
          完成
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.teacher-exercises {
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

.header-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: flex-end;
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

.chapter-select {
  width: 170px;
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

.import-guide {
  padding: 14px 16px;
  border-radius: 12px;
  background: #f7faff;
  color: var(--em-text-secondary);
  font-size: 13px;
  line-height: 1.7;
}

.import-guide p + p {
  margin-top: 4px;
}

.import-form {
  margin-top: 16px;
}

.import-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.import-label {
  color: var(--em-text-secondary);
  font-size: 13px;
}

.picked-file {
  color: var(--em-text);
  font-size: 13px;
  font-weight: 600;
}

.picked-hint,
.import-tip {
  color: var(--em-text-muted);
  font-size: 12px;
}

.import-tip {
  margin-top: 4px;
}

.preview-summary {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
  color: var(--em-text-secondary);
  font-size: 13px;
}

.preview-note {
  color: var(--em-text-muted);
  font-size: 12px;
}

.preview-stem {
  color: var(--em-text);
  font-size: 13px;
  line-height: 1.5;
}

.preview-options,
.preview-answer,
.preview-keywords {
  margin-top: 2px;
  color: var(--em-text-secondary);
  font-size: 12px;
  line-height: 1.5;
}

.preview-errors {
  margin-top: 4px;
  color: #d93025;
  font-size: 12px;
  line-height: 1.5;
}

.auto-keywords {
  margin-top: 4px;
  color: var(--em-text-muted);
  font-size: 11px;
  line-height: 1.3;
}

.done-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 14px;
}

.done-card {
  display: flex;
  min-width: 108px;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  padding: 12px 16px;
  border-radius: 12px;
  background: #f7faff;
}

.done-card strong {
  font-size: 22px;
  font-weight: 750;
  line-height: 1.1;
}

.done-card span {
  color: var(--em-text-muted);
  font-size: 12px;
}

.done-card.ok strong { color: #16a34a; }
.done-card.skip strong { color: #ea8a0a; }
.done-card.fail strong { color: #ef4444; }
.done-card.llm strong { color: var(--em-primary); }

@media (max-width: 1180px) {
  .toolbar {
    flex-direction: column;
    align-items: flex-start;
  }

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

  .header-actions {
    justify-content: flex-start;
  }
}
</style>
