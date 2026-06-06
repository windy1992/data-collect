import { useEffect, useState } from 'react'
import { Button, Form, Input, Modal, Popconfirm, Select, Space, Table, message } from 'antd'
import { Sinker, metaApi, sinkersApi } from '../api'
import JsonField from '../components/JsonField'

export default function Sinkers() {
  const [data, setData] = useState<Sinker[]>([])
  const [types, setTypes] = useState<string[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<Sinker | null>(null)
  const [form] = Form.useForm()
  const currentType = Form.useWatch('type', form)

  const load = async () => setData(await sinkersApi.list())

  useEffect(() => {
    load()
    metaApi.types().then((t) => setTypes(t.sinker))
  }, [])

  const openModal = (record?: Sinker) => {
    setEditing(record ?? null)
    form.resetFields()
    if (record) form.setFieldsValue(record)
    else
      form.setFieldsValue({
        type: 'mysql',
        conn_config: { host: 'localhost', port: 3306, user: 'root', password: '', database: '' },
        field_map: {},
      })
    setOpen(true)
  }

  const submit = async () => {
    const values = await form.validateFields()
    if (typeof values.conn_config === 'string' || typeof values.field_map === 'string') {
      message.error('conn_config 或 field_map 不是合法 JSON')
      return
    }
    if (editing) await sinkersApi.update(editing.id, values)
    else await sinkersApi.create(values)
    message.success('保存成功')
    setOpen(false)
    load()
  }

  const remove = async (id: number) => {
    await sinkersApi.remove(id)
    message.success('已删除')
    load()
  }

  return (
    <>
      <Space style={{ marginBottom: 16 }}>
        <Button type="primary" onClick={() => openModal()}>
          新建入库器
        </Button>
      </Space>
      <Table
        rowKey="id"
        dataSource={data}
        columns={[
          { title: 'ID', dataIndex: 'id', width: 60 },
          { title: '名称', dataIndex: 'name' },
          { title: '类型', dataIndex: 'type', width: 90 },
          { title: '目标(表/index)', dataIndex: 'target' },
          {
            title: '字段映射',
            dataIndex: 'field_map',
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
        title={editing ? '编辑入库器' : '新建入库器'}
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
          <Form.Item name="target" label={currentType === 'es' ? 'Index 名' : '表名'} rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item
            name="conn_config"
            label={
              currentType === 'es'
                ? '连接配置 (JSON: hosts / basic_auth / api_key)'
                : '连接配置 (JSON: host/port/user/password/database)'
            }
          >
            <JsonField />
          </Form.Item>
          <Form.Item name="field_map" label="字段映射 (JSON: {记录字段: 目标列}, 空则原样写入)">
            <JsonField rows={4} placeholder='{"title":"title","price":"price"}' />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}
