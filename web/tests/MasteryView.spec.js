import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import * as ElementPlusIcons from '@element-plus/icons-vue'
import { createMemoryHistory, createRouter } from 'vue-router'

vi.mock('@/api/mastery', () => ({
  getMastery: vi.fn(),
}))

import { getMastery } from '@/api/mastery'
import { formatMastery, masteryLevelLabel } from '@/utils/mastery'
import MasteryView from '@/views/student/MasteryView.vue'

function masteryPayload() {
  return {
    code: 0,
    data: {
      summary: {
        course_count: 1,
        knowledge_count: 2,
        observed_count: 1,
        unobserved_count: 1,
        weak_count: 0,
        average_mastery: 0.4141,
        prior: 0.25,
        weak_threshold: 0.4,
        strong_threshold: 0.7,
      },
      courses: [
        {
          course_id: 1,
          title: '人工智能基础入门',
          description: '从监督学习开始',
          chapter_count: 1,
          knowledge_count: 2,
          average_mastery: 0.4141,
          observed_count: 1,
          weak_count: 0,
          chapters: [
            {
              id: 11,
              title: '第一章 机器学习概述',
              description: '课程导论',
              order_no: 0,
              knowledge_count: 2,
              average_mastery: 0.4141,
              knowledges: [
                {
                  knowledge_id: 101,
                  name: '监督学习',
                  description: '使用带标签的数据训练模型',
                  difficulty: 2,
                  mastery: 0.5781,
                  percent: 58,
                  level: 'medium',
                  level_label: '巩固中',
                  observed: true,
                  attempt_count: 1,
                  correct_count: 1,
                  study_count: 0,
                  last_event_at: '2026-12-24T10:00:00Z',
                  last_event_type: 'exercise_answer',
                  last_event_label: '习题作答',
                },
                {
                  knowledge_id: 102,
                  name: '模型评估',
                  description: '评估模型泛化能力',
                  difficulty: 3,
                  mastery: 0.25,
                  percent: 25,
                  level: 'unobserved',
                  level_label: '未评估',
                  observed: false,
                  attempt_count: 0,
                  correct_count: 0,
                  study_count: 0,
                  last_event_at: null,
                  last_event_type: null,
                  last_event_label: null,
                },
              ],
            },
          ],
        },
      ],
      recent_events: [
        {
          id: 1,
          event_type: 'exercise_answer',
          label: '习题作答',
          summary: '作答习题「监督学习依赖哪类数据？」，得分 100',
          course_id: 1,
          material_id: null,
          exercise_id: 5,
          knowledge_id: 101,
          knowledge_base_id: null,
          payload: { score: 100, is_correct: true },
          created_at: '2026-12-24T10:00:00Z',
        },
      ],
    },
  }
}

async function mountMastery() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/student/mastery', component: MasteryView },
      { path: '/student/courses', component: { template: '<div />' } },
    ],
  })
  await router.push('/student/mastery')
  await router.isReady()

  const wrapper = mount(MasteryView, {
    global: {
      plugins: [router, ElementPlus],
      components: { ...ElementPlusIcons },
    },
  })
  await flushPromises()
  return wrapper
}

describe('MasteryView', () => {
  beforeEach(() => {
    getMastery.mockReset()
    getMastery.mockResolvedValue(masteryPayload())
  })

  it('renders summary cards, knowledge points and recent events', async () => {
    const wrapper = await mountMastery()
    const text = wrapper.text()

    expect(getMastery).toHaveBeenCalledWith(undefined)
    expect(text).toContain('学习掌握度')
    expect(text).toContain('平均掌握度')
    expect(text).toContain('41%')
    expect(text).toContain('1 / 2')
    expect(text).toContain('人工智能基础入门')
    expect(text).toContain('第一章 机器学习概述')
    expect(text).toContain('监督学习')
    expect(text).toContain('巩固中')
    expect(text).toContain('58%')
    expect(text).toContain('答题 1 次 · 答对 1 次 · 完成资料 0 次')
    expect(text).toContain('模型评估')
    expect(text).toContain('未评估')
    expect(text).toContain('25%')
    expect(text).toContain('尚未评估，采用冷启动默认值')
    expect(text).toContain('最近学习行为')
    expect(text).toContain('作答习题「监督学习依赖哪类数据？」，得分 100')
  })

  it('shows join-course guidance when the student has no courses', async () => {
    getMastery.mockResolvedValue({
      code: 0,
      data: {
        summary: {
          course_count: 0,
          knowledge_count: 0,
          observed_count: 0,
          unobserved_count: 0,
          weak_count: 0,
          average_mastery: null,
          prior: 0.25,
        },
        courses: [],
        recent_events: [],
      },
    })
    const wrapper = await mountMastery()
    const text = wrapper.text()

    expect(text).toContain('还没有可分析的课程')
    expect(text).toContain('去加入课程')
    expect(text).toContain('暂无记录')
    expect(text).toContain('浏览资料、完成资料、作答习题或向 AI 学伴提问后')
  })

  it('formats mastery helpers', () => {
    expect(formatMastery(null)).toBe('—')
    expect(formatMastery(0.5781)).toBe('58%')
    expect(formatMastery(0)).toBe('0%')
    expect(masteryLevelLabel('weak')).toBe('待加强')
    expect(masteryLevelLabel('unknown')).toBe('未评估')
  })
})
