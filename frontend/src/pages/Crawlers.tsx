import { useEffect, useState } from 'react'
import { Button, Form, Input, Modal, Popconfirm, Select, Space, Table, message } from 'antd'
import { Crawler, crawlersApi, metaApi } from '../api'
import JsonField from '../components/JsonField'

export default function Crawlers() {
  const [data, setData] = useState<Crawler[]>([])
  const [types, setTypes] = useState<string[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<Crawler | null>(null)
  const [form] = Form.useForm()

  const load = async () => setData(await crawlersApi.list())

  useEffect(() => {
    load()
    metaApi.types().then((t) => setTypes(t.crawler))
  }, [])

  const openModal = (record?: Crawler) => {
    setEditing(record ?? null)
    form.resetFields()
    if (record) form.setFieldsValue(record)
    else form.setFieldsValue({ type: 'http', config: { method: 'GET', timeout: 30, headers: {} } })
    setOpen(true)
  }

  const submit = async () => {
    const values = await form.validateFields()
    if (typeof values.config === 'string') {
      message.error('config 不是合法 JSON')
      return
    }
    if (editing) await crawlersApi.update(editing.id, values)
    else await crawlersApi.create(values)
    message.success('保存成功')
    setOpen(false)
    load()
  }

  const remove = async (id: number) => {
    await crawlersApi.remove(id)
    message.success('已删除')
    load()
  }

  return (
    <>
      <Space style={{ marginBottom: 16 }}>
        <Button type="primary" onClick={() => openModal()}>
          新建爬取器
        </Button>
      </Space>
      <Table
        rowKey="id"
        dataSource={data}
        columns={[
          { title: 'ID', dataIndex: 'id', width: 60 },
          { title: '名称', dataIndex: 'name' },
          { title: '类型', dataIndex: 'type', width: 100 },
          {
            title: '配置',
            dataIndex: 'config',
            render: (c) => <code>{JSON.stringify(c)}</code>,
          },
          {
            title: '操作',
            width: 160,
            render: (_, r) => (
              <Space>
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
        title={editing ? '编辑爬取器' : '新建爬取器'}
        open={open}
        onOk={submit}
        onCancel={() => setOpen(false)}
        width={640}
        destroyOnClose
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="名称" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="type" label="类型" rules={[{ required: true }]}>
            <Select options={types.map((t) => ({ value: t, label: t }))} />
          </Form.Item>
          <Form.Item
            name="config"
            label="传输层默认配置 (JSON: method/headers/timeout/encoding；params/body 请在管道配置)"
          >
            <JsonField placeholder='{"method":"GET","timeout":30,"headers":{}}' />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}
