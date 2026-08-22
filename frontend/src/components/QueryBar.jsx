import React, { useState } from 'react';
import { Search, ArrowRight } from 'lucide-react';

export default function QueryBar({ onSearch, isLoading, sampleQueries }) {
  const [query, setQuery] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!query.trim() || isLoading) return;
    onSearch({
      query: query.trim(),
      max_results: 35,
      top_k_rerank: 15
    });
  };

  const handleSelectSample = (sampleText) => {
    setQuery(sampleText);
    onSearch({
      query: sampleText,
      max_results: 35,
      top_k_rerank: 15
    });
  };

  return (
    <div style={{ width: '100%', maxWidth: '820px', margin: '0 auto' }}>
      {/* Single Search Input Bar */}
      <form onSubmit={handleSubmit} style={{
        display: 'flex',
        alignItems: 'center',
        backgroundColor: 'var(--bg-surface)',
        border: '1px solid var(--border-medium)',
        borderRadius: 'var(--radius-lg)',
        padding: '0.35rem 0.45rem 0.35rem 1rem',
        gap: '0.75rem',
        boxShadow: 'var(--shadow-sm)',
        transition: 'border-color 0.15s ease'
      }}>
        <Search size={20} color="var(--text-muted)" style={{ flexShrink: 0 }} />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Enter clinical or biomedical research query (e.g., Efficacy of semaglutide in NASH)..."
          disabled={isLoading}
          style={{
            flex: 1,
            backgroundColor: 'transparent',
            border: 'none',
            outline: 'none',
            color: 'var(--text-primary)',
            fontSize: '1rem',
            fontFamily: 'inherit'
          }}
        />
        <button
          type="submit"
          disabled={!query.trim() || isLoading}
          className="btn-primary"
          style={{ flexShrink: 0 }}
        >
          {isLoading ? (
            <>
              <div className="spinner" />
              <span>Synthesizing...</span>
            </>
          ) : (
            <>
              <span>Synthesize</span>
              <ArrowRight size={16} />
            </>
          )}
        </button>
      </form>

      {/* Clean, subtle sample queries for quick demonstration */}
      {sampleQueries && sampleQueries.length > 0 && !isLoading && (
        <div style={{
          marginTop: '0.75rem',
          display: 'flex',
          alignItems: 'center',
          gap: '0.5rem',
          flexWrap: 'wrap',
          fontSize: '0.8rem',
          color: 'var(--text-muted)'
        }}>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-faint)' }}>Examples:</span>
          {sampleQueries.slice(0, 3).map((sample, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => handleSelectSample(sample.query)}
              style={{
                background: 'none',
                border: 'none',
                color: 'var(--accent-cyan)',
                cursor: 'pointer',
                fontSize: '0.78rem',
                textDecoration: 'underline',
                textUnderlineOffset: '2px',
                padding: '2px 4px',
                textAlign: 'left'
              }}
            >
              {sample.query.length > 48 ? `${sample.query.slice(0, 48)}...` : sample.query}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
