import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import ElementPlus, { ElMessage } from 'element-plus'
import * as ElementPlusIcons from '@element-plus/icons-vue'

vi.mock('@/api/course', () => ({
  listCourses: vi.fn(),
}))

vi.mock('@/api/material', () => ({
  listMaterials: vi.fn(),
}))

import { listCourses } from '@/api/course'
import { listMaterials } from '@/api/material'
import TeacherHomeView from '@/views/teacher/HomeView.vue'

const coursesPayload = {
  code: 0,
  message: 'ok',
  data: {
    total: 2,
    page: 1,
    page_size: 100,
    items: [
      {
        id: 1,
        title: '人工智能基础入门',
        status: 'approved',
        chapter_count: 2,
        knowledge_count: 5,
        student_count: 3,
        created_at: '2026-10-20T10:00:00',
      },
      {
        id: 2,
        title: '待提交课程',
        status: 'draft',
        chapter_count: 1,
        knowledge_count: 2,
        student_count: 0,
        created_at: '2026-10-18T09:00:00',
      },
    ],
  },
}

function materialsResponse(params) {
  if (params?.status === 'pending') {
    return { code: 0, data: { total: 1, items: [] } }
  }
  if (params?.index_status === 'indexed') {
    return { code: 0, data: { total: 4, items: [] } }
  }
  if (params?.index_status === 'failed') {
    return { code: 0, data: { total: 1, items: [] } }
  }
  return {
    code: 0,
    data: {
      total: 5,
      items: [
        {
          id: 11,
          title: '监督学习讲义',
          status: 'approved',
          index_status: 'indexed',
          course_title: '人工智能基础入门',
          created_at: '2026-10-22T10:00:00',
        },
        {
          id: 12,
          title: '线性回归课件',
          status: 'pending',
          index_status: 'pending',
          course_title: '人工智能基础入门',
          created_at: '2026-10-21T10:00:00',
        },
      ],
    },
  }
}

async function mountHome() {
  const wrapper = mount(TeacherHomeView, {
    global: {
      plugins: [ElementPlus],
      components: { ...ElementPlusIcons },
      stubs: { RouterLink: RouterLinkStub },
    },
  })
  await flushPromises()
  return wrapper
}

describe('TeacherHomeView', () => {
  beforeEach(() => {
    listCourses.mockReset()
    listMaterials.mockReset()
    listCourses.mockResolvedValue(coursesPayload)
    listMaterials.mockImplementation(async (params) => materialsResponse(params))
  })

  it('renders real course and material statistics', async () => {
    const wrapper = await mountHome()
    const text = wrapper.text()

    expect(text).toContain('我的课程')
    expect(text).toContain('已发布 1 门')
    expect(text).toContain('待审核资料')
    expect(text).toContain('等待管理员审核')
    expect(text).toContain('选课人次')
    expect(text).toContain('已索引资料')
    expect(text).toContain('另有 1 份索引失败')
    expect(text).not.toContain('P1.')
    expect(text).not.toContain('阶段二')
    expect(text).not.toContain('接入')
  })

  it('lists recent courses and materials with status tags', async () => {
    const wrapper = await mountHome()

    const items = wrapper.findAll('.activity-item')
    expect(items).toHaveLength(4)
    const text = wrapper.text()
    expect(text).toContain('监督学习讲义')
    expect(text).toContain('人工智能基础入门')
    expect(text).toContain('已索引')
    expect(text).toContain('待审核')
    expect(text).toContain('创建课程')
    expect(text).toContain('上传资料')
  })

  it('degrades to placeholders when requests fail', async () => {
    const errorSpy = vi.spyOn(ElMessage, 'error').mockImplementation(() => {})
    listCourses.mockRejectedValue(new Error('network'))
    listMaterials.mockRejectedValue(new Error('network'))

    const wrapper = await mountHome()
    const values = wrapper.findAll('.stat-body strong').map((node) => node.text())

    expect(values).toEqual(['—', '—', '—', '—'])
    expect(wrapper.text()).toContain('暂无教学动态')
    expect(errorSpy).toHaveBeenCalled()
    errorSpy.mockRestore()
  })
})
