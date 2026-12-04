import './App.css'
import { useEffect, useState } from 'react'
import type { ScanHistoryItem, ScanRecord } from './types/scan'
import { ScanResultCard } from './ScanResultCard'


interface ErrorMessageProps {
  message: string
}

function ErrorMessage({ message }: ErrorMessageProps) {
  if (!message) {
    return null
  }

  return <p className="error-message" role="alert">
    {message}
    </p>
}

function App() {
  const [url, setUrl] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [scanResult, setScanResult] = useState<ScanRecord | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [historyPage, setHistoryPage] = useState(1)
  const [history, setHistory] = useState<ScanHistoryItem[]>([])
  const [historyError, setHistoryError] = useState('')
  const [isDetailLoading, setIsDetailLoading] = useState(false)
  const [isHistoryLoading, setIsHistoryLoading] = useState(true)
  const [selectedScan, setSelectedScan] =
  useState<ScanHistoryItem | null>(null)

  const [detailError, setDetailError] = useState('')

  useEffect(() => {
    async function loadHistory() {

      setIsHistoryLoading(true)
      const offset = (historyPage - 1) * 5

      try {
        const response = await fetch(
        `http://127.0.0.1:8000/api/scans?limit=5&offset=${offset}`,
        {
          signal: AbortSignal.timeout(5000),
        },
      )

        if (!response.ok) {
          setHistoryError('历史记录查询失败')
          return
        }

        const data = await response.json()
        setHistory(data as ScanHistoryItem[])
        setHistoryError('')
      } catch (error) {
        if (error instanceof DOMException && error.name === 'TimeoutError') {
          setHistoryError('历史记录请求超时，请重试')
        } else {
          setHistoryError('无法连接后端')
        }
      } finally {
        setIsHistoryLoading(false)
      }
    }

    loadHistory()
  }, [historyPage])

  async function loadScanDetail(scanId: string) {
  setDetailError('')
  setSelectedScan(null)
  setIsDetailLoading(true)

  try {
    const response = await fetch(
      `http://127.0.0.1:8000/api/scans/${scanId}`,
      {
        signal: AbortSignal.timeout(5000),
      },
    )

    if (!response.ok) {
      setDetailError('扫描详情查询失败')
      return
    }

    const data = await response.json()
    setSelectedScan(data as ScanHistoryItem)
  } catch (error) {
      if (error instanceof DOMException && error.name === 'TimeoutError') {
        setDetailError('扫描详情请求超时，请重试')
      } else {
        setDetailError('无法连接后端')
      }
    } finally {
      setIsDetailLoading(false)
    }
  }

  return (
    <main className="app-shell">
      <header className="app-header">
        <h1>URL Risk Lab</h1>
      </header>

      <form
        className="scanner-panel"
        onSubmit={async (event) => {
          event.preventDefault()
          const trimmedUrl = url.trim()

          if (trimmedUrl === '') {
            setErrorMessage('请输入 URL')
            return
          }

          const lowerUrl = trimmedUrl.toLowerCase()

          if (trimmedUrl.length > 2048) {
            setErrorMessage("URL 不能超过 2048 个字符")
            return
          }

          if (
            !lowerUrl.startsWith('http://') &&
            !lowerUrl.startsWith('https://')
          ) {
            setErrorMessage('URL 必须以 http:// 或 https:// 开头')
            return
          }

          setErrorMessage('')
          setScanResult(null)

          setIsLoading(true)

          try {
            const response = await fetch('http://127.0.0.1:8000/api/scan', {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
              },
              body: JSON.stringify({ url: trimmedUrl }),
              signal: AbortSignal.timeout(5000),
            })

            const data = await response.json()

            if (!response.ok) {
              const message =
                typeof data.detail === 'string'
                  ? data.detail
                  : '扫描失败，请稍后再试。'

              setErrorMessage(message)
              return
            }

            setScanResult(data as ScanRecord)
          } catch (error) {
            if (
              error instanceof DOMException &&
              error.name === 'TimeoutError'
            ) {
              setErrorMessage('扫描请求超时，请重试')
            } else {
              setErrorMessage('无法连接后端，请稍后再试')
            }
          } finally {
            setIsLoading(false)
          }
        }}
      >
        <label htmlFor="url-input">URL</label>
        <input
          id="url-input"
          type="url"
          placeholder="https://example.com/path"
          value={url}
          onChange={(event) => setUrl(event.target.value)}
        />
        <ErrorMessage message={errorMessage} />
        <button type="submit" disabled={isLoading}>
          {isLoading ? '扫描中...' : '检查 URL'}
          </button>
      </form>

      {scanResult !== null && (
        <ScanResultCard result={scanResult} />
      )}

      <section className="history-panel">
        <h2>扫描历史</h2>

        {isHistoryLoading ? (
          <p className='status-message' role="status">
            加载历史记录中...
          </p>
        ) : historyError !== '' ? (
          <ErrorMessage message={historyError} />
        ) : history.length === 0 ? (
          <p className="status-message" role="status">
            暂无历史记录
            </p>
        ) : (
        <table>
          <thead>
            <tr>
              <th>扫描时间</th>
              <th>URL</th>
              <th>风险分数</th>
              <th>标签</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {history.map((item) => (
              <tr key={item.scan_id}>
                <td data-label="扫描时间">
                  {new Date(item.created_at).toLocaleString('zh-CN')}
                </td>
                <td data-label="URL">{item.url_canonical}</td>
                <td data-label="风险分数">
                  {(item.risk_score * 100).toFixed(1)}%
                </td>
                <td data-label="标签">
                  {item.label_result === 'phishing' ? '钓鱼' : '正常'}
                </td>
                <td data-label="操作">
                  <button
                    type="button"
                    onClick={() => {
                      loadScanDetail(item.scan_id)
                    }}
                  >
                    查看详情
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        )}


        {isDetailLoading && <p className="status-message" role="status">
          加载扫描详情中...
        </p>}

        <ErrorMessage message={detailError} />

        {!isDetailLoading && selectedScan !== null && (
          <section className="detail-panel">
            <div className="detail-header">
              <h3>扫描详情</h3>
              <button
                type="button"
                onClick={() => setSelectedScan(null)}
              >
                关闭详情
              </button>
            </div>

            <p>
              <strong>扫描编号：</strong>
              {selectedScan.scan_id}
            </p>
            <p>
              <strong>原始 URL：</strong>
              {selectedScan.url_raw}
            </p>
            <p>
              <strong>规范化 URL：</strong>
              {selectedScan.url_canonical}
            </p>
            <p>
              <strong>风险分数：</strong>
              {(selectedScan.risk_score * 100).toFixed(1)}%
            </p>
            <p>
              <strong>模型标签：</strong>
              {selectedScan.label_result === 'phishing' ? '钓鱼' : '正常'}
            </p>
            <p>
              <strong>请求来源：</strong>
              {selectedScan.request_source}
            </p>
            <p>
              <strong>模型版本：</strong>
              {selectedScan.model_version}
            </p>
            <p>
              <strong>扫描时间：</strong>
              {new Date(selectedScan.created_at).toLocaleString('zh-CN')}
            </p>
          </section>
        )}



        <div className="pagination">
          <button
            type="button"
            disabled={historyPage === 1}
            onClick={() => setHistoryPage(historyPage - 1)}
          >
            上一页
          </button>

          <span>第 {historyPage} 页</span>

          <button
            type="button"
            disabled={history.length < 5}
            onClick={() => setHistoryPage(historyPage + 1)}
          >
            下一页
          </button>
        </div>
      </section>

    </main>
  )
}

export default App
