import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import * as ElementPlusIcons from '@element-plus/icons-vue'

vi.mock('vue-router', async (importOriginal) => {
  const actual = await importOriginal()
  return {
    ...actual,
    useRoute: () => ({ params: { courseId: '1' } }),
  }
})

vi.mock('@/api/course', () => ({
  getCourse: vi.fn(),
}))

vi.mock('@/api/exercise', () => ({
  listExercises: vi.fn(),
  createExercise: vi.fn(),
  updateExercise: vi.fn(),
  deleteExercise: vi.fn(),
  previewExerciseImport: vi.fn(),
  importExercises: vi.fn(),
  downloadExerciseTemplate: vi.fn(),
}))

import { getCourse } from '@/api/course'
import { importExercises, listExercises, previewExerciseImport } from '@/api/exercise'
import ExercisesView from '@/views/teacher/ExercisesView.vue'

function exerciseList() {
  return {
    code: 0,
    message: 'ok',
    data: {
      total: 2,
      page: 1,
      page_size: 10,
      items: [
        {
          id: 11,
          course_id: 1,
          course_title: '人工智能基础入门',
          chapter_id: 1,
          chapter_title: '第一章 导论',
          knowledge_id: 2,
          knowledge_title: '监督学习',
          type: 'single',
          stem: '什么是监督学习？',
          options: [
            { key: 'A', text: '有标签数据训练' },
            { key: 'B', text: '无标签聚类' },
          ],
          correct_answer: 'A',
          keywords: [],
          analysis: '监督学习依赖标签。',
          difficulty: 2,
          answered: false,
          created_at: '2026-12-24T09:00:00',
          updated_at: '2026-12-24T09:00:00',
        },
        {
          id: 12,
          course_id: 1,
          course_title: '人工智能基础入门',
          chapter_id: null,
          chapter_title: null,
          knowledge_id: null,
          knowledge_title: null,
          type: 'short',
          stem: '简述监督学习的基本流程。',
          options: [],
          correct_answer: '使用带标签数据训练并评估',
          keywords: [],
          analysis: null,
          difficulty: 4,
          answered: false,
          created_at: '2026-12-24T09:10:00',
          updated_at: '2026-12-24T09:10:00',
        },
      ],
    },
  }
}

function previewPayload() {
  return {
    code: 0,
    data: {
      llm_enabled: true,
      summary: { total: 2, ok: 1, duplicate: 0, error: 1 },
      items: [
        {
          index: 1,
          status: 'ok',
          type: 'short',
          stem: '简述交叉验证的作用。',
          options: [],
          correct_answer: '将数据划分为多份并取平均结果',
          keywords: [],
          keywords_auto: true,
          analysis: null,
          difficulty: 3,
          errors: [],
        },
        {
          index: 2,
          status: 'error',
          type: 'single',
          stem: '缺少选项的题目',
          options: [],
          correct_answer: 'A',
          keywords: [],
          keywords_auto: false,
          analysis: null,
          difficulty: 3,
          errors: ['单选题至少需要 2 个选项'],
        },
      ],
    },
  }
}

function importPayload() {
  return {
    code: 0,
    message: '已导入 1 道题（跳过 0，失败 1）',
    data: {
      imported: 1,
      skipped: 0,
      failed: 1,
      llm_keywords: 1,
      items: [
        {
          index: 1,
          type: 'short',
          stem: '简述交叉验证的作用。',
          status: 'imported',
          id: 21,
          keywords_source: 'llm',
          keywords: ['划分', '平均'],
          message: '已由本地模型提取关键词',
        },
        {
          index: 2,
          type: 'single',
          stem: '缺少选项的题目',
          status: 'failed',
          message: '单选题至少需要 2 个选项',
        },
      ],
    },
  }
}

async function mountView() {
  const wrapper = mount(ExercisesView, {
    global: {
      plugins: [ElementPlus],
      components: { ...ElementPlusIcons },
      stubs: { RouterLink: RouterLinkStub },
    },
  })
  await flushPromises()
  await flushPromises()
  return wrapper
}

describe('TeacherExercisesView', () => {
  beforeEach(() => {
    getCourse.mockReset()
    listExercises.mockReset()
    previewExerciseImport.mockReset()
    importExercises.mockReset()
    getCourse.mockResolvedValue({
      code: 0,
      data: {
        id: 1,
        title: '人工智能基础入门',
        chapters: [
          { id: 1, title: '第一章 导论', knowledges: [{ id: 2, name: '监督学习' }] },
        ],
      },
    })
    listExercises.mockResolvedValue(exerciseList())
    previewExerciseImport.mockResolvedValue(previewPayload())
    importExercises.mockResolvedValue(importPayload())
  })

  it('renders the fixed course bank with import actions', async () => {
    const wrapper = await mountView()
    const text = wrapper.text()

    expect(text).toContain('人工智能基础入门')
    expect(text).toContain('返回题库课程')
    expect(text).toContain('共 2 道习题')
    expect(text).toContain('下载导入模板')
    expect(text).toContain('导入 Word 题库')
    expect(text).toContain('什么是监督学习？')
    expect(text).toContain('单选题')
    expect(text).toContain('简答题')
    expect(text).toContain('第一章 导论 · 监督学习')
    expect(listExercises).toHaveBeenCalledWith(
      expect.objectContaining({ page: 1, page_size: 10, course_id: '1' }),
    )
  })

  it('opens the create dialog without a course selector', async () => {
    const wrapper = await mountView()

    const createButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('新建习题'))
    await createButton.trigger('click')
    await flushPromises()

    const text = wrapper.text()
    expect(text).toContain('题干')
    expect(text).toContain('选项')
    expect(text).toContain('正确答案')
    expect(text).not.toContain('所属课程')
    expect(wrapper.findAll('.option-row')).toHaveLength(2)
  })

  it('previews and confirms a Word import', async () => {
    const wrapper = await mountView()

    const importButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('导入 Word 题库'))
    await importButton.trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('选择 .docx 文件')
    expect(wrapper.text()).toContain('仅支持')

    const fileInput = wrapper.find('input[type="file"]')
    const file = new File(['fake'], '临时题库.docx', {
      type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    })
    Object.defineProperty(fileInput.element, 'files', {
      value: [file],
      configurable: true,
    })
    await fileInput.trigger('change')
    await flushPromises()
    expect(wrapper.text()).toContain('临时题库.docx')

    const previewButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('解析预览'))
    await previewButton.trigger('click')
    await flushPromises()

    expect(previewExerciseImport).toHaveBeenCalledTimes(1)
    const previewText = wrapper.text()
    expect(previewText).toContain('共识别 2 道题')
    expect(previewText).toContain('简述交叉验证的作用。')
    expect(previewText).toContain('导入时提取关键词')
    expect(previewText).toContain('单选题至少需要 2 个选项')

    const confirmButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('确认导入 1 道题'))
    await confirmButton.trigger('click')
    await flushPromises()

    expect(importExercises).toHaveBeenCalledTimes(1)
    expect(wrapper.text()).toContain('成功导入')
    expect(wrapper.text()).toContain('已由本地模型提取关键词')
    expect(listExercises.mock.calls.length).toBeGreaterThanOrEqual(2)
  })
})
