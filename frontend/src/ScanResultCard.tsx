import type { ScanRecord } from './types/scan'
import { getModelConfidence, getRiskLevel } from './risk'

const riskText = {
    low: '低风险',
    medium: '中风险',
    high: '高风险',
}

interface ScanResultCardProps {
  result: ScanRecord
}

export function ScanResultCard({ result }: ScanResultCardProps) {

    const riskLevel = getRiskLevel(result.risk_score)
    const confidence = getModelConfidence(result.risk_score, result.label_result)
    const riskPercent = (result.risk_score * 100).toFixed(1)
    const confidencePercent = (confidence * 100).toFixed(1)

    return (
    <section
      className={`result-panel risk-${riskLevel}`}
      role='status'
      aria-live='polite'
    >
      <h2>扫描结果</h2>
      <p>风险分数：{riskPercent}%</p>
      <p>扫描编号：{result.scan_id}</p>
      <p className="risk-badge">风险等级：{riskText[riskLevel]}</p>
      <p>模型置信度：{confidencePercent}%</p>
      <div className="feature-section">
      <h3>模型重点关注的特征</h3>

      <ul className="feature-list">
        {result.key_features.map((feature) => (
          <li key={feature.feature}>
            <span>{feature.feature}</span>
            <span>当前值：{feature.value}</span>
            <span>
              重要性：{(feature.importance * 100).toFixed(1)}%
            </span>
          </li>
        ))}
      </ul>

      <p className="feature-note">
        这些特征表示模型整体依赖程度，不代表单条 URL 的因果原因。
      </p>
    </div>

      <p className="result-note">
        结果仅基于URL文本特征，低风险不代表网址一定安全。
      </p>
    </section>
  )
}
