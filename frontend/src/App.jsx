import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import QueryBar from './components/QueryBar';
import GroundedSummary from './components/GroundedSummary';
import EvidenceMatrix from './components/EvidenceMatrix';
import PaperCard from './components/PaperCard';
import CitationDrawer from './components/CitationDrawer';
import { searchBiomedicalEvidence, checkHealth, getSampleQueries } from './services/api';
import { AlertCircle, RefreshCw, FileText, Table, BookOpen } from 'lucide-react';

export default function App() {
  const [sampleQueries, setSampleQueries] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [lastParams, setLastParams] = useState(null);
  const [results, setResults] = useState(null);
  const [activeTab, setActiveTab] = useState('synthesis'); // 'synthesis' | 'matrix' | 'literature'
  const [selectedPmid, setSelectedPmid] = useState(null);
  const [selectedArticle, setSelectedArticle] = useState(null);

  useEffect(() => {
    checkHealth().catch((err) => console.warn('Backend health check:', err));
    getSampleQueries().then(setSampleQueries).catch((err) => console.warn('Sample queries:', err));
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
      setError(err.detail || err.message || 'An error occurred during evidence search.');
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
    const found = results.articles?.find((a) => a.pmid === pmid);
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
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', backgroundColor: 'var(--bg-app)' }}>
      <Navbar />

      <main style={{ flex: 1, maxWidth: '1100px', width: '100%', margin: '0 auto', padding: '2.5rem 1.5rem' }}>
        {/* 1. MedScope AI Title & 2. Subtitle */}
        <section style={{ textAlign: 'center', marginBottom: results ? '2rem' : '3.5rem', marginTop: results ? '0' : '2rem' }}>
          <h1 style={{
            fontSize: '2.25rem',
            fontWeight: 700,
            color: 'var(--text-primary)',
            marginBottom: '0.4rem',
            letterSpacing: '-0.02em'
          }}>
            MedScope AI
          </h1>
          <p style={{
            fontSize: '1rem',
            color: 'var(--text-muted)',
            marginBottom: '1.75rem',
            fontWeight: 400
          }}>
            AI-powered Biomedical Research Assistant
          </p>

          {/* 3. One Search Input & 4. Search/Synthesize Button */}
          <QueryBar
            onSearch={handleSearch}
            isLoading={isLoading}
            sampleQueries={sampleQueries}
          />
        </section>

        {/* Error Notification */}
        {error && (
          <div style={{
            backgroundColor: 'var(--accent-red-subtle)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            borderRadius: 'var(--radius-md)',
            padding: '0.85rem 1.25rem',
            color: '#fca5a5',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
            marginBottom: '1.5rem',
            flexWrap: 'wrap'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <AlertCircle size={18} color="#ef4444" style={{ flexShrink: 0 }} />
              <span style={{ fontSize: '0.88rem' }}>{error}</span>
            </div>
            {lastParams && (
              <button
                type="button"
                onClick={handleRetry}
                disabled={isLoading}
                className="btn-secondary"
                style={{ fontSize: '0.78rem', padding: '4px 10px' }}
              >
                <RefreshCw size={12} />
                <span>Retry</span>
              </button>
            )}
          </div>
        )}

        {/* Loading State */}
        {isLoading && (
          <div style={{
            textAlign: 'center',
            padding: '3rem 1rem',
            color: 'var(--text-muted)'
          }}>
            <div className="spinner" style={{ width: '28px', height: '28px', margin: '0 auto 1rem auto', borderColor: 'rgba(56, 189, 248, 0.2)', borderTopColor: 'var(--accent-cyan)' }} />
            <p style={{ fontSize: '0.92rem', color: 'var(--text-secondary)' }}>
              Retrieving literature from PubMed and reranking with MedCPT...
            </p>
          </div>
        )}

        {/* 5. Results Section */}
        {results && !isLoading && (
          <section style={{ marginTop: '1.5rem' }}>
            {/* View Switcher Tabs */}
            <div style={{
              display: 'flex',
              alignItems: 'center',
              borderBottom: '1px solid var(--border-subtle)',
              marginBottom: '1.25rem',
              gap: '0.5rem'
            }}>
              <button
                type="button"
                onClick={() => setActiveTab('synthesis')}
                style={{
                  background: 'none',
                  border: 'none',
                  borderBottom: activeTab === 'synthesis' ? '2px solid var(--accent-cyan)' : '2px solid transparent',
                  color: activeTab === 'synthesis' ? 'var(--text-primary)' : 'var(--text-muted)',
                  padding: '0.65rem 1rem',
                  fontWeight: 600,
                  fontSize: '0.9rem',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                <FileText size={15} />
                <span>Synthesis</span>
              </button>

              <button
                type="button"
                onClick={() => setActiveTab('matrix')}
                style={{
                  background: 'none',
                  border: 'none',
                  borderBottom: activeTab === 'matrix' ? '2px solid var(--accent-cyan)' : '2px solid transparent',
                  color: activeTab === 'matrix' ? 'var(--text-primary)' : 'var(--text-muted)',
                  padding: '0.65rem 1rem',
                  fontWeight: 600,
                  fontSize: '0.9rem',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                <Table size={15} />
                <span>Evidence Matrix</span>
              </button>

              <button
                type="button"
                onClick={() => setActiveTab('literature')}
                style={{
                  background: 'none',
                  border: 'none',
                  borderBottom: activeTab === 'literature' ? '2px solid var(--accent-cyan)' : '2px solid transparent',
                  color: activeTab === 'literature' ? 'var(--text-primary)' : 'var(--text-muted)',
                  padding: '0.65rem 1rem',
                  fontWeight: 600,
                  fontSize: '0.9rem',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                <BookOpen size={15} />
                <span>Sources ({results.articles?.length || 0})</span>
              </button>
            </div>

            {/* Tab 1: Synthesis */}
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

                {results.articles && results.articles.length > 0 && (
                  <EvidenceMatrix
                    articles={results.articles}
                    onPmidClick={handlePmidClick}
                  />
                )}
              </div>
            )}

            {/* Tab 2: Evidence Matrix */}
            {activeTab === 'matrix' && results.articles && (
              <EvidenceMatrix
                articles={results.articles}
                onPmidClick={handlePmidClick}
              />
            )}

            {/* Tab 3: Literature Sources */}
            {activeTab === 'literature' && results.articles && (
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
      </main>

      {/* Citation Inspector Drawer */}
      {selectedArticle && (
        <CitationDrawer
          pmid={selectedPmid}
          article={selectedArticle}
          onClose={handleCloseDrawer}
        />
      )}

      {/* Clean Minimal Academic Footer */}
      <footer style={{
        borderTop: '1px solid var(--border-subtle)',
        padding: '1.25rem 1.5rem',
        textAlign: 'center',
        fontSize: '0.78rem',
        color: 'var(--text-faint)',
        marginTop: 'auto'
      }}>
        <p>MedScope AI — Biomedical Research Assistant</p>
      </footer>
    </div>
  );
}
