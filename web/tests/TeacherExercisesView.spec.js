import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import * as ElementPlusIcons from '@element-plus/icons-vue'

vi.mock('@/api/course', () => ({
  listCourses: vi.fn(),
  getCourse: vi.fn(),
}))

vi.mock('@/api/exercise', () => ({
  listExercises: vi.fn(),
  createExercise: vi.fn(),
  updateExercise: vi.fn(),
  deleteExercise: vi.fn(),
}))

import { getCourse, listCourses } from '@/api/course'
import { listExercises } from '@/api/exercise'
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
          keywords: ['标签', '训练', '评估'],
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

async function mountView() {
  const wrapper = mount(ExercisesView, {
    global: {
      plugins: [ElementPlus],
      components: { ...ElementPlusIcons },
    },
  })
  await flushPromises()
  await flushPromises()
  return wrapper
}

describe('TeacherExercisesView', () => {
  beforeEach(() => {
    listCourses.mockReset()
    getCourse.mockReset()
    listExercises.mockReset()
    listCourses.mockResolvedValue({
      code: 0,
      data: { items: [{ id: 1, title: '人工智能基础入门' }], total: 1 },
    })
    getCourse.mockResolvedValue({
      code: 0,
      data: {
        id: 1,
        chapters: [
          { id: 1, title: '第一章 导论', knowledges: [{ id: 2, name: '监督学习' }] },
        ],
      },
    })
    listExercises.mockResolvedValue(exerciseList())
  })

  it('renders the exercise table with types and course locations', async () => {
    const wrapper = await mountView()
    const text = wrapper.text()

    expect(text).toContain('题库管理')
    expect(text).toContain('共 2 道习题')
    expect(text).toContain('什么是监督学习？')
    expect(text).toContain('单选题')
    expect(text).toContain('简答题')
    expect(text).toContain('人工智能基础入门 · 第一章 导论 · 监督学习')
    expect(text).toContain('难度 4')
    expect(listExercises).toHaveBeenCalledWith(
      expect.objectContaining({ page: 1, page_size: 10 }),
    )
  })

  it('opens the create dialog with choice options and answer controls', async () => {
    const wrapper = await mountView()

    const createButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('新建习题'))
    await createButton.trigger('click')
    await flushPromises()

    const text = wrapper.text()
    expect(text).toContain('所属课程')
    expect(text).toContain('题干')
    expect(text).toContain('选项')
    expect(text).toContain('正确答案')
    expect(text).toContain('添加选项')
    expect(wrapper.findAll('.option-row')).toHaveLength(2)
  })
})
