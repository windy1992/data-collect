import { useEffect, useState } from 'react'
import {
  Button,
  Form,
  Input,
  Modal,
  Popconfirm,
  Select,
  Space,
  Switch,
  Table,
  Tag,
  message,
} from 'antd'
import {
  Crawler,
  Parser,
  Pipeline,
  Sinker,
  crawlersApi,
  parsersApi,
  pipelineActions,
  pipelinesApi,
  sinkersApi,
} from '../api'
import JsonField from '../components/JsonField'

export default function Pipelines() {
  const [data, setData] = useState<Pipeline[]>([])
  const [crawlers, setCrawlers] = useState<Crawler[]>([])
  const [parsers, setParsers] = useState<Parser[]>([])
  const [sinkers, setSinkers] = useState<Sinker[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<Pipeline | null>(null)
  const [form] = Form.useForm()
  const scheduleType = Form.useWatch('schedule_type', form)
  const [runTarget, setRunTarget] = useState<Pipeline | null>(null)
  const [runForm] = Form.useForm()

  const load = async () => setData(await pipelinesApi.list())

  useEffect(() => {
    load()
    crawlersApi.list().then(setCrawlers)
    parsersApi.list().then(setParsers)
    sinkersApi.list().then(setSinkers)
  }, [])

  const openModal = (record?: Pipeline) => {
    setEditing(record ?? null)
    form.resetFields()
    if (record) form.setFieldsValue(record)
    else
      form.setFieldsValue({
        schedule_type: 'interval',
        schedule_expr: '3600',
        enabled: false,
        request: {},
      })
    setOpen(true)
  }

  const submit = async () => {
    const values = await form.validateFields()
    if (editing) await pipelinesApi.update(editing.id, values)
    else await pipelinesApi.create(values)
    message.success('保存成功')
    setOpen(false)
    load()
  }

  const remove = async (id: number) => {
    await pipelinesApi.remove(id)
    message.success('已删除')
    load()
  }

  const toggle = async (r: Pipeline) => {
    if (r.enabled) await pipelineActions.disable(r.id)
    else await pipelineActions.enable(r.id)
    load()
  }

  const openRun = (record: Pipeline) => {
    setRunTarget(record)
    runForm.resetFields()
    runForm.setFieldsValue({ request: {} })
  }

  const submitRun = async () => {
    const values = await runForm.validateFields()
    if (typeof values.request === 'string') {
      message.error('request 不是合法 JSON')
      return
    }
    const res = await pipelineActions.run(runTarget!.id, values.request)
    message.success(res.message || '已触发')
    setRunTarget(null)
  }

  return (
    <>
      <Space style={{ marginBottom: 16 }}>
        <Button type="primary" onClick={() => openModal()}>
          新建采集管道
        </Button>
      </Space>
      <Table
        rowKey="id"
        dataSource={data}
        columns={[
          { title: 'ID', dataIndex: 'id', width: 60 },
          { title: '名称', dataIndex: 'name' },
          { title: 'URL', dataIndex: 'url', ellipsis: true },
          {
            title: '调度',
            render: (_, r) => (
              <span>
                {r.schedule_type === 'cron' ? `cron: ${r.schedule_expr}` : `每 ${r.schedule_expr}s`}
              </span>
            ),
          },
          {
            title: '状态',
            render: (_, r) =>
              r.enabled ? <Tag color="green">运行中</Tag> : <Tag>已停用</Tag>,
          },
          {
            title: '操作',
            width: 280,
            render: (_, r) => (
              <Space>
                <a onClick={() => openRun(r)}>立即执行</a>
                <a onClick={() => toggle(r)}>{r.enabled ? '停用' : '启用'}</a>
                <a onClick={() => openModal(r)}>编辑</a>
                <Popconfirm title="确认删除?" onConfirm={() => remove(r.id)}>
                  <a style={{ color: 'red' }}>删除</a>
                </Popconfirm>
              </Space>
            ),
          },
        ]}
      />
      <Modal
        title={editing ? '编辑采集管道' : '新建采集管道'}
        open={open}
        onOk={submit}
        onCancel={() => setOpen(false)}
        width={680}
        destroyOnClose
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="名称" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="url" label="目标 URL" rules={[{ required: true }]}>
            <Input placeholder="https://example.com/api" />
          </Form.Item>
          <Form.Item
            name="request"
            label="请求上下文 (JSON: params/body/body_type/headers, 覆盖爬取器默认)"
          >
            <JsonField
              rows={4}
              placeholder='{"params":{"page":1},"body":null,"body_type":"json","headers":{}}'
            />
          </Form.Item>
          <Form.Item name="crawler_id" label="爬取器" rules={[{ required: true }]}>
            <Select
              options={crawlers.map((c) => ({ value: c.id, label: `${c.name} (${c.type})` }))}
            />
          </Form.Item>
          <Form.Item name="parser_id" label="解析器" rules={[{ required: true }]}>
            <Select
              options={parsers.map((p) => ({ value: p.id, label: `${p.name} (${p.type})` }))}
            />
          </Form.Item>
          <Form.Item name="sinker_id" label="入库器" rules={[{ required: true }]}>
            <Select
              options={sinkers.map((s) => ({ value: s.id, label: `${s.name} (${s.type})` }))}
            />
          </Form.Item>
          <Form.Item name="schedule_type" label="调度类型" rules={[{ required: true }]}>
            <Select
              options={[
                { value: 'interval', label: '固定间隔 (秒)' },
                { value: 'cron', label: 'Cron 表达式' },
              ]}
            />
          </Form.Item>
          <Form.Item
            name="schedule_expr"
            label={scheduleType === 'cron' ? 'Cron 表达式 (分 时 日 月 周)' : '间隔秒数'}
            rules={[{ required: true }]}
          >
            <Input placeholder={scheduleType === 'cron' ? '*/5 * * * *' : '3600'} />
          </Form.Item>
          <Form.Item name="enabled" label="启用调度" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
      <Modal
        title={`立即执行: ${runTarget?.name ?? ''}`}
        open={!!runTarget}
        onOk={submitRun}
        onCancel={() => setRunTarget(null)}
        width={600}
        destroyOnClose
      >
        <Form form={runForm} layout="vertical">
          <Form.Item
            name="request"
            label="本次请求覆盖 (JSON, 留空则用管道默认; 可含 url/params/body/headers)"
          >
            <JsonField rows={5} placeholder='{"params":{"page":2}}' />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}
