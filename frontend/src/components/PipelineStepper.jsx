import React from 'react';
import { CheckCircle2, Clock, Cpu, Database, Search, Sparkles, Layers } from 'lucide-react';

export default function PipelineStepper({ metrics, isLoading, activeStep }) {
  const steps = [
    {
      id: 1,
      title: 'MeSH & Concept Expansion',
      desc: 'Clinical PICO & MeSH boolean query construction',
      icon: Search,
      time: metrics ? `${metrics.query_parsing_ms}ms` : null
    },
    {
      id: 2,
      title: 'PubMed API Retrieval',
      desc: metrics ? `${metrics.candidate_count} candidates fetched` : 'Live NCBI E-Utilities XML fetch',
      icon: Database,
      time: metrics ? `${(metrics.pubmed_fetch_ms / 1000).toFixed(2)}s` : null
    },
    {
      id: 3,
      title: 'Evidence Extraction',
      desc: 'Classifying study design, sample size (n), & outcomes',
      icon: Layers,
      time: metrics ? `${metrics.evidence_extraction_ms}ms` : null
    },
    {
      id: 4,
      title: 'MedCPT Bi-Encoder Search',
      desc: 'Dense 768-d vector similarity filtering',
      icon: Sparkles,
      time: metrics ? `${(metrics.medcpt_embed_ms / 1000).toFixed(2)}s` : null
    },
    {
      id: 5,
      title: 'MedCPT Neural Reranking',
      desc: metrics ? `Top ${metrics.reranked_count} evidence papers selected` : 'Cross-encoder query-article pair scoring',
      icon: Cpu,
      time: metrics ? `${(metrics.medcpt_rerank_ms / 1000).toFixed(2)}s` : null
    },
    {
      id: 6,
      title: 'Grounded SLM Synthesis',
      desc: 'Rigorous RAG generation with verified [PMID] tags',
      icon: CheckCircle2,
      time: metrics ? `${(metrics.synthesis_ms / 1000).toFixed(2)}s` : null
    }
  ];

  return (
    <div className="glass-panel" style={{ padding: '1rem 1.5rem', margin: '1.5rem 0' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem' }}>
        <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--cyan-bright)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
          MedScope Retrieval & Synthesis Pipeline
        </span>
        {metrics && (
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', background: 'rgba(255,255,255,0.05)', padding: '2px 8px', borderRadius: '6px' }}>
            Total Pipeline Latency: <strong style={{ color: 'var(--emerald-bright)' }}>{(metrics.total_ms / 1000).toFixed(2)}s</strong>
          </span>
        )}
      </div>

      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))',
        gap: '0.75rem'
      }}>
        {steps.map((step) => {
          const Icon = step.icon;
          const isDone = Boolean(metrics);
          const isCurrent = isLoading;

          return (
            <div
              key={step.id}
              style={{
                background: 'rgba(0, 0, 0, 0.25)',
                border: `1px solid ${isDone ? 'rgba(16, 185, 129, 0.3)' : 'var(--border-subtle)'}`,
                borderRadius: '10px',
                padding: '0.75rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '4px',
                position: 'relative',
                overflow: 'hidden'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <div style={{
                  width: '24px',
                  height: '24px',
                  borderRadius: '6px',
                  background: isDone ? 'rgba(16, 185, 129, 0.2)' : 'rgba(6, 182, 212, 0.15)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center'
                }}>
                  <Icon size={14} color={isDone ? '#34d399' : '#38bdf8'} />
                </div>
                {step.time && (
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', fontFamily: 'JetBrains Mono' }}>
                    {step.time}
                  </span>
                )}
              </div>

              <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)', marginTop: '4px' }}>
                {step.title}
              </span>

              <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', lineHeight: 1.3 }}>
                {step.desc}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
