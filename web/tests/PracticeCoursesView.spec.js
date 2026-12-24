import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import * as ElementPlusIcons from '@element-plus/icons-vue'

vi.mock('@/api/exercise', () => ({
  getPracticeCourses: vi.fn(),
}))

import { getPracticeCourses } from '@/api/exercise'
import PracticeCoursesView from '@/views/student/PracticeCoursesView.vue'

function courseItems() {
  return {
    code: 0,
    data: {
      items: [
        {
          course_id: 6,
          title: '人工智能基础入门',
          description: '从监督学习到模型评估',
          teacher: 'teacher',
          chapter_count: 2,
          knowledge_count: 4,
          exercise_total: 7,
          answered: 3,
          correct: 2,
          wrong: 1,
        },
        {
          course_id: 7,
          title: '数据结构与算法',
          description: null,
          teacher: 'teacher',
          chapter_count: 2,
          knowledge_count: 4,
          exercise_total: 0,
          answered: 0,
          correct: 0,
          wrong: 0,
        },
      ],
    },
  }
}

async function mountView() {
  const wrapper = mount(PracticeCoursesView, {
    global: {
      plugins: [ElementPlus],
      components: { ...ElementPlusIcons },
      stubs: { RouterLink: { template: '<a><slot /></a>' } },
    },
  })
  await flushPromises()
  return wrapper
}

describe('PracticeCoursesView', () => {
  beforeEach(() => {
    getPracticeCourses.mockReset()
    getPracticeCourses.mockResolvedValue(courseItems())
  })

  it('renders joined courses with exercise progress and stats', async () => {
    const wrapper = await mountView()
    const text = wrapper.text()

    expect(text).toContain('习题练习')
    expect(text).toContain('人工智能基础入门')
    expect(text).toContain('7 道习题')
    expect(text).toContain('3 / 7')
    expect(text).toContain('67%')
    expect(text).toContain('数据结构与算法')
    expect(text).toContain('暂无习题')
    expect(wrapper.findAll('.course-card')).toHaveLength(2)
  })

  it('shows guidance when the student has no courses', async () => {
    getPracticeCourses.mockResolvedValue({ code: 0, data: { items: [] } })
    const wrapper = await mountView()

    expect(wrapper.text()).toContain('还没有可练习的课程')
    expect(wrapper.text()).toContain('去加入课程')
  })
})
