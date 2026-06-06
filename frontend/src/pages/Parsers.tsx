import { useEffect, useState } from 'react'
import { Button, Form, Input, Modal, Popconfirm, Select, Space, Table, message } from 'antd'
import { Parser, metaApi, parsersApi } from '../api'
import JsonField from '../components/JsonField'

const SCRIPT_PLACEHOLDER = `data = json.loads(raw["content"])
result = [{"title": x["t"]} for x in data["list"]]`

export default function Parsers() {
  const [data, setData] = useState<Parser[]>([])
  const [types, setTypes] = useState<string[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<Parser | null>(null)
  const [form] = Form.useForm()
  const currentType = Form.useWatch('type', form)

  const load = async () => setData(await parsersApi.list())

  useEffect(() => {
    load()
    metaApi.types().then((t) => setTypes(t.parser))
  }, [])

  const openModal = (record?: Parser) => {
    setEditing(record ?? null)
    form.resetFields()
    if (record) form.setFieldsValue(record)
    else form.setFieldsValue({ type: 'html', rules: { fields: {} } })
    setOpen(true)
  }

  const submit = async () => {
    const values = await form.validateFields()
    if (values.type !== 'script' && typeof values.rules === 'string') {
      message.error('rules 不是合法 JSON')
      return
    }
    if (editing) await parsersApi.update(editing.id, values)
    else await parsersApi.create(values)
    message.success('保存成功')
    setOpen(false)
    load()
  }

  const remove = async (id: number) => {
    await parsersApi.remove(id)
    message.success('已删除')
    load()
  }

  return (
    <>
      <Space style={{ marginBottom: 16 }}>
        <Button type="primary" onClick={() => openModal()}>
          新建解析器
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
            title: '规则/脚本',
            render: (_, r) =>
              r.type === 'script' ? (
                <code>script ({(r.script || '').length} 字符)</code>
              ) : (
                <code>{JSON.stringify(r.rules)}</code>
              ),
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
        title={editing ? '编辑解析器' : '新建解析器'}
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
          <Form.Item name="type" label="类型" rules={[{ required: true }]}>
            <Select options={types.map((t) => ({ value: t, label: t }))} />
          </Form.Item>
          {currentType === 'script' ? (
            <Form.Item
              name="script"
              label="自定义脚本 (可用 raw / json / re, 结果赋值给 result)"
            >
              <Input.TextArea
                rows={10}
                placeholder={SCRIPT_PLACEHOLDER}
                style={{ fontFamily: 'monospace' }}
              />
            </Form.Item>
          ) : (
            <Form.Item
              name="rules"
              label="规则 (JSON: row_selector / fields{字段: {selector,type,attr,multiple}})"
            >
              <JsonField
                rows={10}
                placeholder='{"row_selector":".item","fields":{"title":{"selector":".t","type":"css","attr":"text"}}}'
              />
            </Form.Item>
          )}
        </Form>
      </Modal>
    </>
  )
}
