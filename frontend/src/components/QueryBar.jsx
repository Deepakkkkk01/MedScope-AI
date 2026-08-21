import React, { useState } from 'react';
import { Search, Sparkles, SlidersHorizontal, ArrowRight, BookOpen, Clock, Tag, Layers } from 'lucide-react';

export default function QueryBar({ onSearch, isLoading, sampleQueries }) {
  const [query, setQuery] = useState('');
  const [showFilters, setShowFilters] = useState(false);
  const [topKRerank, setTopKRerank] = useState(15);
  const [selectedStudyTypes, setSelectedStudyTypes] = useState([]);
  const [minYear, setMinYear] = useState('');

  const studyTypes = [
    'Randomized Controlled Trial (RCT)',
    'Systematic Review / Meta-Analysis',
    'Clinical Trial',
    'Prospective Cohort Study'
  ];

  const paperCountPresets = [10, 20, 30, 50];

  const handleToggleStudyType = (type) => {
    if (selectedStudyTypes.includes(type)) {
      setSelectedStudyTypes(selectedStudyTypes.filter(t => t !== type));
    } else {
      setSelectedStudyTypes([...selectedStudyTypes, type]);
    }
  };

  const handlePaperCountChange = (count) => {
    const validCount = Math.max(5, Math.min(50, count));
    setTopKRerank(validCount);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!query.trim() || isLoading) return;
    const computedMaxResults = Math.min(Math.max(topKRerank * 2, 35), 100);
    onSearch({
      query: query.trim(),
      max_results: computedMaxResults,
      top_k_rerank: topKRerank,
      study_type_filter: selectedStudyTypes.length > 0 ? selectedStudyTypes : null,
      min_year: minYear ? parseInt(minYear) : null
    });
  };

  const handleSelectSample = (sample) => {
    setQuery(sample.query);
    const computedMaxResults = Math.min(Math.max(topKRerank * 2, 35), 100);
    onSearch({
      query: sample.query,
      max_results: computedMaxResults,
      top_k_rerank: topKRerank,
      study_type_filter: selectedStudyTypes.length > 0 ? selectedStudyTypes : null,
      min_year: minYear ? parseInt(minYear) : null
    });
  };

  return (
    <div style={{ maxWidth: '1000px', margin: '0 auto', width: '100%' }}>
      {/* Main Search Box */}
      <form onSubmit={handleSubmit} className="glass-panel" style={{
        padding: '0.6rem 0.8rem 0.6rem 1.25rem',
        display: 'flex',
        alignItems: 'center',
        gap: '12px',
        boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4), 0 0 20px rgba(6, 182, 212, 0.15)',
        border: '1px solid rgba(6, 182, 212, 0.25)',
        borderRadius: '16px'
      }}>
        <Search size={22} color="var(--cyan-bright)" style={{ flexShrink: 0 }} />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask any clinical or biomedical research question (e.g. 'What is the efficacy of semaglutide in NASH?')..."
          style={{
            flex: 1,
            background: 'transparent',
            border: 'none',
            outline: 'none',
            color: 'var(--text-primary)',
            fontSize: '1.05rem',
            fontFamily: 'inherit'
          }}
          disabled={isLoading}
        />

        <button
          type="button"
          onClick={() => setShowFilters(!showFilters)}
          style={{
            background: showFilters ? 'rgba(6, 182, 212, 0.2)' : 'rgba(255, 255, 255, 0.05)',
            border: `1px solid ${showFilters ? 'var(--cyan-bright)' : 'var(--border-subtle)'}`,
            borderRadius: '10px',
            padding: '8px 12px',
            color: showFilters ? 'var(--cyan-bright)' : 'var(--text-secondary)',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            fontSize: '0.85rem',
            transition: 'all 0.2s ease'
          }}
        >
          <SlidersHorizontal size={16} />
          <span>Filters {topKRerank !== 15 ? `(${topKRerank} papers)` : ''}</span>
        </button>

        <button
          type="submit"
          disabled={!query.trim() || isLoading}
          style={{
            background: query.trim() && !isLoading ? 'linear-gradient(135deg, #06b6d4, #3b82f6)' : 'rgba(255, 255, 255, 0.1)',
            color: '#ffffff',
            border: 'none',
            borderRadius: '10px',
            padding: '10px 20px',
            fontWeight: 600,
            fontSize: '0.95rem',
            cursor: query.trim() && !isLoading ? 'pointer' : 'not-allowed',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            boxShadow: query.trim() && !isLoading ? '0 0 15px rgba(6, 182, 212, 0.4)' : 'none',
            transition: 'all 0.2s ease'
          }}
        >
          {isLoading ? (
            <>
              <div style={{
                width: '16px',
                height: '16px',
                border: '2px solid rgba(255,255,255,0.3)',
                borderTopColor: '#ffffff',
                borderRadius: '50%',
                animation: 'spin 1s linear infinite'
              }} />
              <span>Analyzing...</span>
            </>
          ) : (
            <>
              <span>Synthesize</span>
              <ArrowRight size={18} />
            </>
          )}
        </button>
      </form>

      {/* Expandable Advanced Filters */}
      {showFilters && (
        <div className="glass-panel" style={{
          marginTop: '0.75rem',
          padding: '1.25rem',
          borderRadius: '12px',
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
          gap: '1.25rem'
        }}>
          {/* Configurable Target Paper Count (Top-N) */}
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '8px', fontWeight: 600 }}>
              Target Top-N Papers: <strong style={{ color: 'var(--cyan-bright)' }}>{topKRerank} papers</strong>
            </label>
            <div style={{ display: 'flex', gap: '6px', marginBottom: '8px' }}>
              {paperCountPresets.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() => handlePaperCountChange(preset)}
                  style={{
                    flex: 1,
                    background: topKRerank === preset ? 'rgba(6, 182, 212, 0.25)' : 'rgba(255, 255, 255, 0.05)',
                    border: `1px solid ${topKRerank === preset ? 'var(--cyan-bright)' : 'var(--border-subtle)'}`,
                    color: topKRerank === preset ? 'var(--cyan-bright)' : 'var(--text-secondary)',
                    padding: '6px 8px',
                    borderRadius: '6px',
                    fontSize: '0.75rem',
                    fontWeight: 600,
                    cursor: 'pointer',
                    transition: 'all 0.15s ease'
                  }}
                >
                  {preset} papers
                </button>
              ))}
            </div>
            <input
              type="range"
              min="5"
              max="50"
              step="5"
              value={topKRerank}
              onChange={(e) => handlePaperCountChange(Number(e.target.value))}
              style={{ width: '100%', accentColor: 'var(--cyan-bright)' }}
            />
          </div>

          {/* Study Design Selection */}
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '8px', fontWeight: 600 }}>
              Study Design Filter
            </label>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
              {studyTypes.map(st => {
                const isSelected = selectedStudyTypes.includes(st);
                return (
                  <button
                    key={st}
                    type="button"
                    onClick={() => handleToggleStudyType(st)}
                    style={{
                      background: isSelected ? 'rgba(6, 182, 212, 0.2)' : 'rgba(255, 255, 255, 0.05)',
                      border: `1px solid ${isSelected ? 'var(--cyan-bright)' : 'var(--border-subtle)'}`,
                      color: isSelected ? 'var(--cyan-bright)' : 'var(--text-secondary)',
                      padding: '4px 10px',
                      borderRadius: '6px',
                      fontSize: '0.75rem',
                      cursor: 'pointer'
                    }}
                  >
                    {st}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Min Publication Year */}
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '8px', fontWeight: 600 }}>
              Minimum Publication Year
            </label>
            <input
              type="number"
              min="1990"
              max="2026"
              placeholder="e.g. 2020 (Leave blank for all)"
              value={minYear}
              onChange={(e) => setMinYear(e.target.value)}
              style={{
                width: '100%',
                background: 'rgba(0, 0, 0, 0.3)',
                border: '1px solid var(--border-subtle)',
                borderRadius: '8px',
                padding: '6px 10px',
                color: 'var(--text-primary)',
                fontSize: '0.85rem'
              }}
            />
          </div>
        </div>
      )}

      {/* Preset Biomedical Query Cards */}
      {sampleQueries && sampleQueries.length > 0 && !isLoading && (
        <div style={{ marginTop: '1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            <Sparkles size={14} color="var(--cyan-bright)" />
            <span>Example Clinical Inquiries:</span>
          </div>
          <div style={{ display: 'flex', gap: '8px', overflowX: 'auto', paddingBottom: '6px' }}>
            {sampleQueries.slice(0, 4).map((sample, idx) => (
              <button
                key={idx}
                onClick={() => handleSelectSample(sample)}
                style={{
                  background: 'rgba(255, 255, 255, 0.03)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: '10px',
                  padding: '8px 12px',
                  textAlign: 'left',
                  cursor: 'pointer',
                  flexShrink: 0,
                  maxWidth: '300px',
                  transition: 'all 0.2s ease'
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.borderColor = 'rgba(6, 182, 212, 0.4)';
                  e.currentTarget.style.background = 'rgba(6, 182, 212, 0.06)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.borderColor = 'var(--border-subtle)';
                  e.currentTarget.style.background = 'rgba(255, 255, 255, 0.03)';
                }}
              >
                <span style={{ fontSize: '0.7rem', color: 'var(--cyan-bright)', fontWeight: 600, display: 'block', marginBottom: '2px' }}>
                  {sample.domain}
                </span>
                <span style={{ fontSize: '0.8rem', color: 'var(--text-primary)', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                  {sample.query}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
