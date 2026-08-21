import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import QueryBar from './components/QueryBar';
import PipelineStepper from './components/PipelineStepper';
import GroundedSummary from './components/GroundedSummary';
import EvidenceMatrix from './components/EvidenceMatrix';
import PaperCard from './components/PaperCard';
import CitationDrawer from './components/CitationDrawer';
import { searchBiomedicalEvidence, checkHealth, getSampleQueries } from './services/api';
import { Sparkles, FileText, Database, ShieldCheck, Activity, AlertCircle, RefreshCw, Layers } from 'lucide-react';

export default function App() {
  const [health, setHealth] = useState(null);
  const [sampleQueries, setSampleQueries] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [lastParams, setLastParams] = useState(null);
  const [results, setResults] = useState(null);
  const [activeTab, setActiveTab] = useState('synthesis'); // 'synthesis' | 'literature'
  const [selectedPmid, setSelectedPmid] = useState(null);
  const [selectedArticle, setSelectedArticle] = useState(null);

  useEffect(() => {
    // Load initial health and sample queries
    checkHealth().then(setHealth).catch(err => console.warn('Backend offline:', err));
    getSampleQueries().then(setSampleQueries).catch(err => console.warn('Sample queries failed:', err));
  }, []);

  const handleSearch = async (searchParams) => {
    setIsLoading(true);
    setError(null);
    setLastParams(searchParams);
    try {
      const data = await searchBiomedicalEvidence(searchParams);
      setResults(data);
      setActiveTab('synthesis');
    } catch (err) {
      console.error('Search error:', err);
      setError(err.detail || err.message || 'An error occurred during evidence synthesis.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleRetry = () => {
    if (lastParams) {
      handleSearch(lastParams);
    }
  };

  const handlePmidClick = (pmid) => {
    if (!results) return;
    const found = results.articles.find(a => a.pmid === pmid);
    if (found) {
      setSelectedArticle(found);
      setSelectedPmid(pmid);
    }
  };

  const handleCloseDrawer = () => {
    setSelectedPmid(null);
    setSelectedArticle(null);
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <Navbar health={health} />

      <main style={{ flex: 1, maxWidth: '1440px', width: '100%', margin: '0 auto', padding: '2rem' }}>
        {/* Top Hero / Search */}
        <section style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
          <h1 style={{
            fontSize: '2.6rem',
            fontWeight: 800,
            marginBottom: '0.75rem',
            background: 'linear-gradient(135deg, #ffffff 30%, #38bdf8 70%, #818cf8 100%)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent'
          }}>
            Biomedical GenAI Research Assistant
          </h1>
          <p style={{
            fontSize: '1.05rem',
            color: 'var(--text-secondary)',
            maxWidth: '750px',
            margin: '0 auto 2rem auto',
            lineHeight: 1.6
          }}>
            Ask any clinical question to retrieve live PubMed literature, rerank with MedCPT neural encoders, and generate citation-grounded evidence syntheses.
          </p>

          <QueryBar
            onSearch={handleSearch}
            isLoading={isLoading}
            sampleQueries={sampleQueries}
          />
        </section>

        {/* Error Notification with 1-Click Retry */}
        {error && (
          <div style={{
            background: 'rgba(239, 68, 68, 0.12)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            borderRadius: '12px',
            padding: '1rem 1.5rem',
            color: '#fca5a5',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
            marginBottom: '2rem',
            flexWrap: 'wrap'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              <AlertCircle size={20} color="#f87171" style={{ flexShrink: 0 }} />
              <span style={{ fontSize: '0.92rem' }}>{error}</span>
            </div>
            {lastParams && (
              <button
                onClick={handleRetry}
                disabled={isLoading}
                style={{
                  background: 'rgba(239, 68, 68, 0.2)',
                  border: '1px solid rgba(239, 68, 68, 0.4)',
                  color: '#ffffff',
                  borderRadius: '8px',
                  padding: '6px 14px',
                  fontSize: '0.82rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  transition: 'all 0.15s ease'
                }}
              >
                <RefreshCw size={14} />
                <span>Retry Query</span>
              </button>
            )}
          </div>
        )}

        {/* Pipeline Execution Stepper */}
        {(isLoading || results) && (
          <PipelineStepper
            metrics={results?.metrics}
            isLoading={isLoading}
          />
        )}

        {/* Results Presentation */}
        {results && !isLoading && (
          <section style={{ marginTop: '2rem' }}>
            {/* View Tabs */}
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              borderBottom: '1px solid var(--border-subtle)',
              marginBottom: '1.5rem',
              flexWrap: 'wrap',
              gap: '1rem'
            }}>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={() => setActiveTab('synthesis')}
                  style={{
                    background: activeTab === 'synthesis' ? 'rgba(6, 182, 212, 0.15)' : 'transparent',
                    border: 'none',
                    borderBottom: activeTab === 'synthesis' ? '2px solid var(--cyan-bright)' : '2px solid transparent',
                    color: activeTab === 'synthesis' ? 'var(--cyan-bright)' : 'var(--text-secondary)',
                    padding: '10px 16px',
                    fontWeight: 600,
                    fontSize: '0.95rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px'
                  }}
                >
                  <Sparkles size={16} />
                  <span>Evidence Synthesis & Matrix</span>
                </button>

                <button
                  onClick={() => setActiveTab('literature')}
                  style={{
                    background: activeTab === 'literature' ? 'rgba(6, 182, 212, 0.15)' : 'transparent',
                    border: 'none',
                    borderBottom: activeTab === 'literature' ? '2px solid var(--cyan-bright)' : '2px solid transparent',
                    color: activeTab === 'literature' ? 'var(--cyan-bright)' : 'var(--text-secondary)',
                    padding: '10px 16px',
                    fontWeight: 600,
                    fontSize: '0.95rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px'
                  }}
                >
                  <Database size={16} />
                  <span>Reranked Literature ({results.articles.length})</span>
                </button>
              </div>

              {/* Concepts Tags */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                {results.concepts?.mesh_terms?.map((mesh, idx) => (
                  <span key={idx} className="badge badge-cyan" style={{ fontSize: '0.7rem' }}>
                    MeSH: {mesh}
                  </span>
                ))}
              </div>
            </div>

            {/* Tab 1: Synthesis & Evidence Matrix */}
            {activeTab === 'synthesis' && (
              <div>
                <GroundedSummary
                  markdown={results.summary_markdown}
                  query={results.query}
                  citations={results.citations}
                  isBiomedicalScope={results.is_biomedical_scope}
                  evidenceSufficiency={results.evidence_sufficiency}
                  onPmidClick={handlePmidClick}
                />

                {results.articles.length > 0 && (
                  <EvidenceMatrix
                    articles={results.articles}
                    onPmidClick={handlePmidClick}
                  />
                )}
              </div>
            )}

            {/* Tab 2: Literature Cards */}
            {activeTab === 'literature' && (
              <div>
                {results.articles.map((art) => (
                  <PaperCard
                    key={art.pmid}
                    article={art}
                    onInspect={handlePmidClick}
                  />
                ))}
              </div>
            )}
          </section>
        )}

        {/* Empty State Showcase */}
        {!results && !isLoading && (
          <section style={{
            marginTop: '3rem',
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
            gap: '1.5rem'
          }}>
            <div className="glass-panel" style={{ padding: '1.5rem' }}>
              <div style={{
                width: '42px',
                height: '42px',
                borderRadius: '10px',
                background: 'rgba(6, 182, 212, 0.15)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                marginBottom: '1rem'
              }}>
                <Database size={22} color="var(--cyan-bright)" />
              </div>
              <h3 style={{ fontSize: '1.1rem', marginBottom: '0.5rem' }}>Live NCBI PubMed Retrieval</h3>
              <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                Directly fetches peer-reviewed articles using NCBI E-utilities with automatic MeSH entity expansion and structured XML extraction.
              </p>
            </div>

            <div className="glass-panel" style={{ padding: '1.5rem' }}>
              <div style={{
                width: '42px',
                height: '42px',
                borderRadius: '10px',
                background: 'rgba(99, 102, 241, 0.15)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                marginBottom: '1rem'
              }}>
                <Sparkles size={22} color="var(--indigo-bright)" />
              </div>
              <h3 style={{ fontSize: '1.1rem', marginBottom: '0.5rem' }}>MedCPT Neural Reranking</h3>
              <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                Dual-stage neural ranking with NCBI MedCPT Bi-Encoder semantic vector search and Cross-Encoder fine-grained pair scoring.
              </p>
            </div>

            <div className="glass-panel" style={{ padding: '1.5rem' }}>
              <div style={{
                width: '42px',
                height: '42px',
                borderRadius: '10px',
                background: 'rgba(16, 185, 129, 0.15)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                marginBottom: '1rem'
              }}>
                <ShieldCheck size={22} color="var(--emerald-bright)" />
              </div>
              <h3 style={{ fontSize: '1.1rem', marginBottom: '0.5rem' }}>Citation-Grounded Synthesis</h3>
              <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                RAG synthesis strictly constrained to extracted evidence units with verified, clickable [PMID:XXXXXX] badges linking each claim to its primary source.
              </p>
            </div>
          </section>
        )}
      </main>

      {/* Citation Inspector Drawer */}
      {selectedArticle && (
        <CitationDrawer
          pmid={selectedPmid}
          article={selectedArticle}
          onClose={handleCloseDrawer}
        />
      )}

      {/* Footer */}
      <footer style={{
        borderTop: '1px solid var(--border-subtle)',
        padding: '1.5rem 2rem',
        textAlign: 'center',
        fontSize: '0.8rem',
        color: 'var(--text-muted)',
        marginTop: '3rem'
      }}>
        <p>MedScope 2.0 • Biomedical GenAI Research Assistant • Grounded in NCBI PubMed & MedCPT Neural Architecture</p>
      </footer>
    </div>
  );
}

