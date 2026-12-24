import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import * as ElementPlusIcons from '@element-plus/icons-vue'

vi.mock('@/api/course', () => ({
  listCourses: vi.fn(),
  getCourse: vi.fn(),
}))

vi.mock('@/api/exercise', () => ({
  listPractice: vi.fn(),
  listMistakes: vi.fn(),
  submitExercise: vi.fn(),
}))

import { listCourses } from '@/api/course'
import { listMistakes, listPractice, submitExercise } from '@/api/exercise'
import PracticeView from '@/views/student/PracticeView.vue'

const wrongShort = {
  id: 12,
  course_id: 1,
  course_title: '人工智能基础入门',
  chapter_id: 1,
  chapter_title: '第一章 导论',
  knowledge_id: 2,
  knowledge_title: '监督学习',
  type: 'short',
  stem: '简述监督学习的基本流程。',
  options: [],
  difficulty: 4,
  answered: true,
  my_answer: '只写了标签',
  my_score: 33,
  is_correct: false,
  correct_answer: '使用带标签数据训练并评估',
  keywords: ['标签', '训练', '评估'],
  matched_keywords: ['标签'],
  analysis: '关注标签、训练与评估三个环节。',
  submitted_at: '2026-12-24T10:00:00',
}

const openSingle = {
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
  difficulty: 2,
  answered: false,
}

function practicePayload() {
  return {
    code: 0,
    message: 'ok',
    data: {
      items: [openSingle, wrongShort],
      total: 4,
      page: 1,
      page_size: 10,
      summary: { total: 4, answered: 1, correct: 0, wrong: 1 },
    },
  }
}

async function mountView() {
  const wrapper = mount(PracticeView, {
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

describe('StudentPracticeView', () => {
  beforeEach(() => {
    listCourses.mockReset()
    listPractice.mockReset()
    listMistakes.mockReset()
    submitExercise.mockReset()
    listCourses.mockResolvedValue({
      code: 0,
      data: { items: [{ id: 1, title: '人工智能基础入门' }], total: 1 },
    })
    listPractice.mockResolvedValue(practicePayload())
    listMistakes.mockResolvedValue({
      code: 0,
      data: {
        items: [wrongShort],
        total: 1,
        page: 1,
        page_size: 10,
        summary: { total: 4, answered: 1, correct: 0, wrong: 1 },
      },
    })
    submitExercise.mockResolvedValue({ code: 0, data: { ...openSingle, answered: true } })
  })

  it('renders summary, unanswered question and answered result with analysis', async () => {
    const wrapper = await mountView()
    const text = wrapper.text()

    expect(text).toContain('习题练习')
    expect(wrapper.findAll('.summary-value').map((node) => node.text())).toEqual([
      '4',
      '1',
      '0',
      '1',
    ])
    expect(text).toContain('什么是监督学习？')
    expect(text).toContain('A. 有标签数据训练')
    expect(text).toContain('B. 无标签聚类')
    expect(text).toContain('部分正确 · 33 分')
    expect(text).toContain('我的答案')
    expect(text).toContain('正确答案')
    expect(text).toContain('命中关键词')
    expect(text).toContain('标签')
    expect(text).toContain('关注标签、训练与评估三个环节。')
    expect(listPractice).toHaveBeenCalledWith(
      expect.objectContaining({ page: 1, page_size: 10 }),
    )

    const cards = wrapper.findAll('.exercise-card')
    expect(cards).toHaveLength(2)
    const submitButton = cards[0].findAll('button').find((b) => b.text().includes('提交答案'))
    expect(submitButton.attributes('disabled')).toBeDefined()
  })

  it('submits a selected answer and reloads the list', async () => {
    const wrapper = await mountView()
    const firstCard = wrapper.findAll('.exercise-card')[0]

    const radioB = firstCard
      .findAll('input[type="radio"]')
      .find((input) => input.attributes('value') === 'B')
    await radioB.setValue(true)

    const submitButton = firstCard
      .findAll('button')
      .find((button) => button.text().includes('提交答案'))
    expect(submitButton.attributes('disabled')).toBeUndefined()
    await submitButton.trigger('click')
    await flushPromises()

    expect(submitExercise).toHaveBeenCalledWith(11, 'B')
    expect(listPractice.mock.calls.length).toBeGreaterThanOrEqual(2)
  })

  it('switches to the mistake tab and loads mistakes', async () => {
    const wrapper = await mountView()

    const wrongOption = wrapper.findAll('.el-radio-button input[type="radio"]')[2]
    await wrongOption.setValue(true)
    await flushPromises()

    expect(listMistakes).toHaveBeenCalledWith(
      expect.objectContaining({ page: 1, page_size: 10 }),
    )
  })
})
