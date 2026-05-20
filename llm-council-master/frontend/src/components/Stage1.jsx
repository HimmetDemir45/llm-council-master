import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import rehypeHighlight from 'rehype-highlight';
import './Stage1.css';

const rehypePlugins = [rehypeHighlight];

export default function Stage1({ responses }) {
  const [activeTab, setActiveTab] = useState(0);

  if (!responses || responses.length === 0) {
    return null;
  }

  const safeIndex = Math.min(activeTab, responses.length - 1);

  return (
    <div className="stage stage1">
      <h3 className="stage-title">Stage 1: Bireysel Yanıtlar</h3>

      <div className="tabs" role="tablist">
        {responses.map((resp, index) => (
          <button
            key={index}
            role="tab"
            aria-selected={safeIndex === index}
            className={`tab ${safeIndex === index ? 'active' : ''}`}
            onClick={() => setActiveTab(index)}
          >
            {resp.model.split('/')[1] || resp.model}
          </button>
        ))}
      </div>

      <div className="tab-content">
        <div className="model-name">{responses[safeIndex].model}</div>
        <div className="response-text markdown-content">
          <ReactMarkdown rehypePlugins={rehypePlugins}>
            {responses[safeIndex].response}
          </ReactMarkdown>
        </div>
      </div>
    </div>
  );
}
