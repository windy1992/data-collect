import { Layout, Menu } from 'antd'
import {
  ApiOutlined,
  CloudDownloadOutlined,
  DashboardOutlined,
  DatabaseOutlined,
  FilterOutlined,
  UnorderedListOutlined,
} from '@ant-design/icons'
import { Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import Crawlers from './pages/Crawlers'
import Parsers from './pages/Parsers'
import Sinkers from './pages/Sinkers'
import Pipelines from './pages/Pipelines'
import Tasks from './pages/Tasks'

const { Header, Sider, Content } = Layout

const items = [
  { key: '/dashboard', icon: <DashboardOutlined />, label: <Link to="/dashboard">仪表盘</Link> },
  { key: '/crawlers', icon: <CloudDownloadOutlined />, label: <Link to="/crawlers">爬取器</Link> },
  { key: '/parsers', icon: <FilterOutlined />, label: <Link to="/parsers">解析器</Link> },
  { key: '/sinkers', icon: <DatabaseOutlined />, label: <Link to="/sinkers">入库器</Link> },
  { key: '/pipelines', icon: <ApiOutlined />, label: <Link to="/pipelines">采集管道</Link> },
  { key: '/tasks', icon: <UnorderedListOutlined />, label: <Link to="/tasks">任务监控</Link> },
]

export default function App() {
  const location = useLocation()
  const selected = '/' + (location.pathname.split('/')[1] || 'dashboard')

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider theme="dark" breakpoint="lg" collapsedWidth="0">
        <div
          style={{
            color: '#fff',
            fontSize: 16,
            fontWeight: 600,
            textAlign: 'center',
            padding: '16px 8px',
          }}
        >
          数据采集平台
        </div>
        <Menu theme="dark" mode="inline" selectedKeys={[selected]} items={items} />
      </Sider>
      <Layout>
        <Header style={{ background: '#fff', paddingLeft: 24, fontWeight: 600 }}>
          数据采集 / 解析 / 入库 管理后台
        </Header>
        <Content style={{ margin: 16, padding: 16, background: '#fff', borderRadius: 8 }}>
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/crawlers" element={<Crawlers />} />
            <Route path="/parsers" element={<Parsers />} />
            <Route path="/sinkers" element={<Sinkers />} />
            <Route path="/pipelines" element={<Pipelines />} />
            <Route path="/tasks" element={<Tasks />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}
