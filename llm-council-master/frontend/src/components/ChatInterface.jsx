import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import rehypeHighlight from 'rehype-highlight';
import 'highlight.js/styles/github-dark.css';
import Stage1 from './Stage1';
import Stage2 from './Stage2';
import Stage3 from './Stage3';
import { downloadMarkdown } from '../utils/exportMarkdown';
import './ChatInterface.css';

const MAX_INPUT_LENGTH = 5000;
const NEAR_BOTTOM_PX = 80;

const rehypePlugins = [rehypeHighlight];

export default function ChatInterface({
  conversation,
  onSendMessage,
  onCancel,
  isLoading,
}) {
  const [input, setInput] = useState('');
  const messagesContainerRef = useRef(null);
  const messagesEndRef = useRef(null);
  const autoScrollRef = useRef(true);

  const handleScroll = () => {
    const el = messagesContainerRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    autoScrollRef.current = distanceFromBottom < NEAR_BOTTOM_PX;
  };

  useEffect(() => {
    if (autoScrollRef.current) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [conversation]);

  const overLimit = input.length > MAX_INPUT_LENGTH;

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isLoading || overLimit) return;
    onSendMessage(trimmed);
    setInput('');
    autoScrollRef.current = true;
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleExport = () => {
    if (!conversation) return;
    downloadMarkdown(conversation);
  };

  if (!conversation) {
    return (
      <div className="chat-interface">
        <div className="empty-state">
          <h2>LLM Council'a Hoş Geldin</h2>
          <p>Başlamak için yeni bir konuşma oluştur</p>
        </div>
      </div>
    );
  }

  const hasMessages = conversation.messages.length > 0;

  return (
    <div className="chat-interface">
      {hasMessages && (
        <div className="chat-header">
          <h2>{conversation.title || 'Konuşma'}</h2>
          <button
            type="button"
            className="export-button"
            onClick={handleExport}
            title="Markdown olarak dışa aktar"
          >
            ⇩ Dışa Aktar
          </button>
        </div>
      )}

      <div
        className="messages-container"
        ref={messagesContainerRef}
        onScroll={handleScroll}
      >
        {!hasMessages ? (
          <div className="empty-state">
            <h2>Bir konuşma başlat</h2>
            <p>Konseye danışmak için bir soru sor</p>
          </div>
        ) : (
          conversation.messages.map((msg, index) => (
            <div key={index} className="message-group">
              {msg.role === 'user' ? (
                <div className="user-message">
                  <div className="message-label">Sen</div>
                  <div className="message-content">
                    <div className="markdown-content">
                      <ReactMarkdown rehypePlugins={rehypePlugins}>
                        {msg.content}
                      </ReactMarkdown>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="assistant-message">
                  <div className="message-label">LLM Council</div>

                  {msg.loading?.stage1 && (
                    <div className="stage-loading">
                      <div className="spinner"></div>
                      <span>Stage 1 çalışıyor: Bireysel yanıtlar toplanıyor...</span>
                    </div>
                  )}
                  {msg.stage1 && <Stage1 responses={msg.stage1} />}

                  {msg.loading?.stage2 && (
                    <div className="stage-loading">
                      <div className="spinner"></div>
                      <span>Stage 2 çalışıyor: Eşler arası sıralama...</span>
                    </div>
                  )}
                  {msg.stage2 && (
                    <Stage2
                      rankings={msg.stage2}
                      labelToModel={msg.metadata?.label_to_model}
                      aggregateRankings={msg.metadata?.aggregate_rankings}
                    />
                  )}

                  {msg.loading?.stage3 && (
                    <div className="stage-loading">
                      <div className="spinner"></div>
                      <span>Stage 3 çalışıyor: Final sentez...</span>
                    </div>
                  )}
                  {msg.stage3 && <Stage3 finalResponse={msg.stage3} />}
                </div>
              )}
            </div>
          ))
        )}

        <div ref={messagesEndRef} />
      </div>

      <form className="input-form" onSubmit={handleSubmit}>
        <div className="input-form-row">
          <textarea
            className={`message-input ${overLimit ? 'over-limit' : ''}`}
            placeholder="Sorunu yaz... (Shift+Enter yeni satır, Enter gönder)"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={isLoading}
            rows={3}
            maxLength={MAX_INPUT_LENGTH + 200}
          />
          {isLoading && onCancel ? (
            <button
              type="button"
              className="cancel-button"
              onClick={onCancel}
            >
              Durdur
            </button>
          ) : (
            <button
              type="submit"
              className="send-button"
              disabled={!input.trim() || isLoading || overLimit}
            >
              Gönder
            </button>
          )}
        </div>
        <div className="input-meta">
          <span className={`char-counter ${overLimit ? 'over' : ''}`}>
            {input.length} / {MAX_INPUT_LENGTH}
          </span>
          {overLimit && (
            <span className="char-warning">Maksimum uzunluk aşıldı</span>
          )}
        </div>
      </form>
    </div>
  );
}
