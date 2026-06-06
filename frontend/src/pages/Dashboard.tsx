import { useEffect, useState } from 'react'
import { Card, Col, Row, Statistic } from 'antd'
import {
  crawlersApi,
  parsersApi,
  pipelinesApi,
  sinkersApi,
  tasksApi,
} from '../api'

export default function Dashboard() {
  const [stats, setStats] = useState({
    crawlers: 0,
    parsers: 0,
    sinkers: 0,
    pipelines: 0,
    success: 0,
    failed: 0,
  })

  useEffect(() => {
    const run = async () => {
      const [c, p, s, pl, succ, fail] = await Promise.all([
        crawlersApi.list(),
        parsersApi.list(),
        sinkersApi.list(),
        pipelinesApi.list(),
        tasksApi.list({ status: 'success', limit: 500 }),
        tasksApi.list({ status: 'failed', limit: 500 }),
      ])
      setStats({
        crawlers: c.length,
        parsers: p.length,
        sinkers: s.length,
        pipelines: pl.length,
        success: succ.length,
        failed: fail.length,
      })
    }
    run()
  }, [])

  const cards = [
    { title: '爬取器', value: stats.crawlers },
    { title: '解析器', value: stats.parsers },
    { title: '入库器', value: stats.sinkers },
    { title: '采集管道', value: stats.pipelines },
    { title: '成功任务', value: stats.success },
    { title: '失败任务', value: stats.failed },
  ]

  return (
    <Row gutter={[16, 16]}>
      {cards.map((c) => (
        <Col xs={12} sm={8} md={8} lg={4} key={c.title}>
          <Card>
            <Statistic
              title={c.title}
              value={c.value}
              valueStyle={c.title === '失败任务' && c.value > 0 ? { color: '#cf1322' } : undefined}
            />
          </Card>
        </Col>
      ))}
    </Row>
  )
}
