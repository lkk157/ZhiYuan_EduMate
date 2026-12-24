import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import * as ElementPlusIcons from '@element-plus/icons-vue'

vi.mock('@/api/exercise', () => ({
  getExerciseCourses: vi.fn(),
}))

import { getExerciseCourses } from '@/api/exercise'
import ExerciseCoursesView from '@/views/teacher/ExerciseCoursesView.vue'

function courseItems() {
  return {
    code: 0,
    data: {
      items: [
        {
          course_id: 6,
          title: '人工智能基础入门',
          description: '从监督学习到模型评估',
          status: 'approved',
          teacher: 'teacher',
          chapter_count: 2,
          knowledge_count: 4,
          exercise_total: 5,
          type_counts: { single: 2, multiple: 1, judge: 1, short: 1 },
          updated_at: '2026-12-24T10:00:00',
        },
        {
          course_id: 8,
          title: '草稿课程',
          description: null,
          status: 'draft',
          teacher: 'teacher',
          chapter_count: 1,
          knowledge_count: 0,
          exercise_total: 0,
          type_counts: { single: 0, multiple: 0, judge: 0, short: 0 },
          updated_at: null,
        },
      ],
    },
  }
}

async function mountView() {
  const wrapper = mount(ExerciseCoursesView, {
    global: {
      plugins: [ElementPlus],
      components: { ...ElementPlusIcons },
      stubs: { RouterLink: { template: '<a><slot /></a>' } },
    },
  })
  await flushPromises()
  return wrapper
}

describe('ExerciseCoursesView', () => {
  beforeEach(() => {
    getExerciseCourses.mockReset()
    getExerciseCourses.mockResolvedValue(courseItems())
  })

  it('renders teacher courses with exercise type breakdown', async () => {
    const wrapper = await mountView()
    const text = wrapper.text()

    expect(text).toContain('题库管理')
    expect(text).toContain('人工智能基础入门')
    expect(text).toContain('共 5 道习题')
    expect(text).toContain('已发布')
    expect(wrapper.findAll('.course-card')).toHaveLength(2)
    const typeCells = wrapper.findAll('.course-card')[0].findAll('.type-cell')
    expect(typeCells.map((cell) => cell.text().replace(/\s+/g, ''))).toEqual([
      '单选题2',
      '多选题1',
      '判断题1',
      '简答题1',
    ])
    expect(text).toContain('草稿课程')
    expect(text).toContain('还没有习题，点击开始建设题库')
  })

  it('shows empty guidance when the teacher has no courses', async () => {
    getExerciseCourses.mockResolvedValue({ code: 0, data: { items: [] } })
    const wrapper = await mountView()

    expect(wrapper.text()).toContain('还没有创建的课程')
    expect(wrapper.text()).toContain('去创建课程')
  })
})
