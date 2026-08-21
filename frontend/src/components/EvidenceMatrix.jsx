import React from 'react';
import { Table, ExternalLink, Shield, CheckCircle, Info, Sparkles } from 'lucide-react';

export default function EvidenceMatrix({ articles, onPmidClick }) {
  if (!articles || articles.length === 0) return null;

  return (
    <div className="glass-panel" style={{ padding: '1.5rem', marginTop: '1.5rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Table size={18} color="var(--cyan-bright)" />
          <h3 style={{ fontSize: '1.15rem', fontWeight: 700, margin: 0 }}>
            Comparative Evidence Matrix
          </h3>
        </div>
        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          Showing {articles.length} reranked studies
        </span>
      </div>

      <div style={{ overflowX: 'auto' }}>
        <table style={{
          width: '100%',
          borderCollapse: 'separate',
          borderSpacing: '0 6px',
          fontSize: '0.85rem'
        }}>
          <thead>
            <tr style={{ color: 'var(--text-muted)', textAlign: 'left', fontSize: '0.75rem', textTransform: 'uppercase' }}>
              <th style={{ padding: '8px 12px' }}>PMID</th>
              <th style={{ padding: '8px 12px' }}>Alignment</th>
              <th style={{ padding: '8px 12px' }}>Study Design</th>
              <th style={{ padding: '8px 12px' }}>Cohort (n)</th>
              <th style={{ padding: '8px 12px' }}>Endpoints & Biomarkers</th>
              <th style={{ padding: '8px 12px' }}>Key Findings</th>
              <th style={{ padding: '8px 12px' }} title="Display Relevance Score computed from MedCPT Cross-Encoder neural logits">MedCPT Relevance</th>
              <th style={{ padding: '8px 12px' }}>Grade</th>
            </tr>
          </thead>
          <tbody>
            {articles.map((art) => {
              const scorePercent = art.cross_encoder_score !== undefined && art.cross_encoder_score !== null
                ? Math.round(art.cross_encoder_score * 100)
                : Math.round((art.bi_encoder_score || 0.5) * 100);

              let gradeBadgeClass = 'badge-cyan';
              if (art.evidence_strength === 'High') gradeBadgeClass = 'badge-emerald';
              else if (art.evidence_strength === 'Moderate') gradeBadgeClass = 'badge-indigo';
              else if (art.evidence_strength === 'Preliminary') gradeBadgeClass = 'badge-amber';

              let alignBadgeClass = 'badge-cyan';
              let alignLabel = 'Direct';
              if (art.alignment_tier === 'PARTIAL') {
                alignBadgeClass = 'badge-indigo';
                alignLabel = 'Partial';
              } else if (art.alignment_tier === 'WEAK') {
                alignBadgeClass = 'badge-amber';
                alignLabel = 'Weak';
              } else if (art.alignment_tier === 'MISMATCHED') {
                alignBadgeClass = 'badge-red';
                alignLabel = 'Mismatch';
              }

              return (
                <tr
                  key={art.pmid}
                  onClick={() => onPmidClick(art.pmid)}
                  style={{
                    background: 'rgba(0, 0, 0, 0.25)',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.background = 'rgba(6, 182, 212, 0.08)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.background = 'rgba(0, 0, 0, 0.25)';
                  }}
                >
                  <td style={{ padding: '10px 12px', borderTopLeftRadius: '8px', borderBottomLeftRadius: '8px' }}>
                    <span className="pmid-badge">
                      {art.pmid}
                    </span>
                  </td>

                  <td style={{ padding: '10px 12px' }}>
                    <span className={`badge ${alignBadgeClass}`} style={{ fontSize: '0.7rem' }}>
                      {alignLabel}
                    </span>
                  </td>

                  <td style={{ padding: '10px 12px', color: 'var(--text-primary)', fontWeight: 500 }}>
                    {art.study_design}
                  </td>

                  <td style={{ padding: '10px 12px', color: 'var(--text-secondary)', fontFamily: 'JetBrains Mono' }}>
                    {art.sample_size || 'N/A'}
                  </td>

                  <td style={{ padding: '10px 12px' }}>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                      {art.endpoints.slice(0, 2).map((ep, idx) => (
                        <span key={idx} style={{
                          background: 'rgba(255, 255, 255, 0.05)',
                          border: '1px solid var(--border-subtle)',
                          borderRadius: '4px',
                          padding: '2px 6px',
                          fontSize: '0.7rem',
                          color: '#cbd5e1'
                        }}>
                          {ep}
                        </span>
                      ))}
                    </div>
                  </td>

                  <td style={{ padding: '10px 12px', color: '#cbd5e1', maxWidth: '280px', lineHeight: 1.4 }}>
                    <div style={{
                      display: '-webkit-box',
                      WebkitLineClamp: 2,
                      WebkitBoxOrient: 'vertical',
                      overflow: 'hidden'
                    }}>
                      {art.key_findings || art.abstract.slice(0, 120)}
                    </div>
                  </td>

                  <td style={{ padding: '10px 12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <div style={{
                        flex: 1,
                        height: '6px',
                        background: 'rgba(255, 255, 255, 0.1)',
                        borderRadius: '3px',
                        overflow: 'hidden',
                        minWidth: '45px'
                      }}>
                        <div style={{
                          width: `${scorePercent}%`,
                          height: '100%',
                          background: 'linear-gradient(90deg, #06b6d4, #10b981)'
                        }} />
                      </div>
                      <span style={{ fontSize: '0.75rem', fontFamily: 'JetBrains Mono', color: 'var(--cyan-bright)' }}>
                        {scorePercent}%
                      </span>
                    </div>
                  </td>

                  <td style={{ padding: '10px 12px', borderTopRightRadius: '8px', borderBottomRightRadius: '8px' }}>
                    <span className={`badge ${gradeBadgeClass}`}>
                      {art.evidence_strength}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

