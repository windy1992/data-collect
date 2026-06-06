import { useEffect, useState } from 'react'
import { Button, Modal, Select, Space, Table, Tag, Tooltip, message } from 'antd'
import { ReloadOutlined } from '@ant-design/icons'
import { Task, tasksApi } from '../api'

const STATUS_COLORS: Record<string, string> = {
  pending: 'default',
  crawling: 'processing',
  parsing: 'processing',
  sinking: 'processing',
  success: 'success',
  failed: 'error',
}

export default function Tasks() {
  const [data, setData] = useState<Task[]>([])
  const [status, setStatus] = useState<string | undefined>()
  const [loading, setLoading] = useState(false)
  const [detail, setDetail] = useState<Task | null>(null)

  const load = async () => {
    setLoading(true)
    try {
      setData(await tasksApi.list({ status, limit: 200 }))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    const timer = setInterval(load, 5000)
    return () => clearInterval(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status])

  const retry = async (id: number) => {
    const res = await tasksApi.retry(id)
    message.success(res.message || '已重试')
    load()
  }

  return (
    <>
      <Space style={{ marginBottom: 16 }}>
        <Select
          allowClear
          placeholder="按状态过滤"
          style={{ width: 160 }}
          value={status}
          onChange={setStatus}
          options={[
            'pending',
            'crawling',
            'parsing',
            'sinking',
            'success',
            'failed',
          ].map((s) => ({ value: s, label: s }))}
        />
        <Button icon={<ReloadOutlined />} onClick={load}>
          刷新
        </Button>
      </Space>
      <Table
        rowKey="id"
        loading={loading}
        dataSource={data}
        columns={[
          { title: 'ID', dataIndex: 'id', width: 70 },
          { title: '管道', dataIndex: 'pipeline_id', width: 80 },
          {
            title: '来源任务',
            dataIndex: 'parent_task_id',
            width: 90,
            render: (p) => (p ? `#${p}` : '-'),
          },
          {
            title: '状态',
            dataIndex: 'status',
            width: 110,
            render: (s) => <Tag color={STATUS_COLORS[s] || 'default'}>{s}</Tag>,
          },
          { title: '阶段', dataIndex: 'stage', width: 90 },
          { title: '重试次数', dataIndex: 'retry_count', width: 90 },
          {
            title: '错误',
            dataIndex: 'error',
            ellipsis: true,
            render: (e) =>
              e ? (
                <Tooltip title={e}>
                  <span style={{ color: 'red' }}>{e}</span>
                </Tooltip>
              ) : (
                '-'
              ),
          },
          { title: '更新时间', dataIndex: 'updated_at', width: 180 },
          {
            title: '操作',
            width: 140,
            render: (_, r) => (
              <Space>
                <a onClick={() => setDetail(r)}>详情</a>
                {r.status === 'failed' && <a onClick={() => retry(r.id)}>重试</a>}
              </Space>
            ),
          },
        ]}
      />
      <Modal
        title={`任务 #${detail?.id} 详情`}
        open={!!detail}
        footer={null}
        onCancel={() => setDetail(null)}
        width={680}
      >
        <pre style={{ maxHeight: 480, overflow: 'auto' }}>
          {JSON.stringify(detail, null, 2)}
        </pre>
      </Modal>
    </>
  )
}
