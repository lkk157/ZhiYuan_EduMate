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
  listPractice: vi.fn(),
  listMistakes: vi.fn(),
  submitExercise: vi.fn(),
}))

import { getCourse } from '@/api/course'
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
    getCourse.mockReset()
    listPractice.mockReset()
    listMistakes.mockReset()
    submitExercise.mockReset()
    getCourse.mockResolvedValue({
      code: 0,
      data: {
        id: 1,
        title: '人工智能基础入门',
        chapters: [{ id: 1, title: '第一章 导论', knowledges: [] }],
      },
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

  it('renders the fixed course, summary and questions', async () => {
    const wrapper = await mountView()
    const text = wrapper.text()

    expect(text).toContain('人工智能基础入门')
    expect(text).toContain('返回课程列表')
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
      expect.objectContaining({ page: 1, page_size: 10, course_id: '1' }),
    )

    const cards = wrapper.findAll('.exercise-card')
    expect(cards).toHaveLength(2)
    const submitButton = cards[0].findAll('button').find((b) => b.text().includes('提交答案'))
    expect(submitButton.attributes('disabled')).toBeDefined()
  })

  it('keeps original options visible after answering with result marks', async () => {
    listPractice.mockResolvedValue({
      code: 0,
      data: {
        items: [
          {
            ...openSingle,
            answered: true,
            my_answer: 'B',
            my_score: 0,
            is_correct: false,
            correct_answer: 'A',
            keywords: [],
            analysis: '监督学习依赖带标签数据。',
            submitted_at: '2026-12-24T10:00:00',
          },
        ],
        total: 1,
        page: 1,
        page_size: 10,
        summary: { total: 1, answered: 1, correct: 0, wrong: 1 },
      },
    })

    const wrapper = await mountView()
    const card = wrapper.find('.exercise-card')
    const options = card.findAll('.option-item.read-only')

    expect(card.text()).toContain('什么是监督学习？')
    expect(options).toHaveLength(2)
    expect(options[0].text()).toContain('A')
    expect(options[0].text()).toContain('有标签数据训练')
    expect(options[0].text()).toContain('正确答案')
    expect(options[0].classes()).toContain('is-correct')
    expect(options[1].text()).toContain('B')
    expect(options[1].text()).toContain('无标签聚类')
    expect(options[1].text()).toContain('我的选择')
    expect(options[1].classes()).toContain('is-wrong')
    expect(card.findAll('input[type="radio"]')).toHaveLength(0)
    expect(card.text()).toContain('回答错误 · 0 分')
    expect(card.text()).toContain('监督学习依赖带标签数据。')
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

  it('switches to the mistake tab and loads mistakes for this course', async () => {
    const wrapper = await mountView()

    const wrongOption = wrapper.findAll('.el-radio-button input[type="radio"]')[2]
    await wrongOption.setValue(true)
    await flushPromises()

    expect(listMistakes).toHaveBeenCalledWith(
      expect.objectContaining({ page: 1, page_size: 10, course_id: '1' }),
    )
  })
})
