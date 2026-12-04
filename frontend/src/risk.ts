export type RiskLevel = 'low' | 'medium' | 'high'
import type { RiskLabel } from './types/scan'

export function getRiskLevel(riskScore: number): RiskLevel {
    if (riskScore < 0.1)
        return 'low'
    else if (riskScore < 0.5)
        return 'medium'
    else
        return 'high'
}

export function getModelConfidence(
    riskScore: number,
    label: RiskLabel,
):number {
    if (label === 'normal')
        return 1-riskScore
    else
        return riskScore
}
