import { useState, useMemo, useRef, useEffect } from 'react';
import './Sidebar.css';

export default function Sidebar({
  conversations,
  currentConversationId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  onRenameConversation,
  isOpen,
  onClose,
}) {
  const [search, setSearch] = useState('');
  const [renamingId, setRenamingId] = useState(null);
  const [renameValue, setRenameValue] = useState('');
  const renameInputRef = useRef(null);

  useEffect(() => {
    if (renamingId && renameInputRef.current) {
      renameInputRef.current.focus();
      renameInputRef.current.select();
    }
  }, [renamingId]);

  const filtered = useMemo(() => {
    if (!search.trim()) return conversations;
    const q = search.trim().toLowerCase();
    return conversations.filter((c) =>
      (c.title || 'New Conversation').toLowerCase().includes(q)
    );
  }, [conversations, search]);

  const startRename = (e, conv) => {
    e.stopPropagation();
    setRenamingId(conv.id);
    setRenameValue(conv.title || 'New Conversation');
  };

  const commitRename = async () => {
    const id = renamingId;
    const value = renameValue.trim();
    setRenamingId(null);
    if (!id || !value) return;
    await onRenameConversation(id, value);
  };

  const cancelRename = () => {
    setRenamingId(null);
    setRenameValue('');
  };

  const handleDelete = (e, conv) => {
    e.stopPropagation();
    const title = conv.title || 'New Conversation';
    if (window.confirm(`"${title}" konuşmasını silmek istediğine emin misin?`)) {
      onDeleteConversation(conv.id);
    }
  };

  return (
    <aside className={`sidebar ${isOpen ? 'open' : ''}`} aria-label="Konuşmalar">
      <div className="sidebar-header">
        <div className="sidebar-header-row">
          <h1>LLM Council</h1>
          <button
            className="sidebar-close-btn"
            onClick={onClose}
            aria-label="Kenar çubuğunu kapat"
          >
            ×
          </button>
        </div>
        <button className="new-conversation-btn" onClick={onNewConversation}>
          + Yeni Konuşma
        </button>
        <div className="sidebar-search">
          <input
            type="search"
            placeholder="Konuşmalarda ara..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            aria-label="Konuşmalarda ara"
          />
        </div>
      </div>

      <div className="conversation-list">
        {filtered.length === 0 ? (
          <div className="no-conversations">
            {search ? 'Eşleşen konuşma yok' : 'Henüz konuşma yok'}
          </div>
        ) : (
          filtered.map((conv) => (
            <div
              key={conv.id}
              className={`conversation-item ${
                conv.id === currentConversationId ? 'active' : ''
              }`}
              onClick={() => {
                if (renamingId === conv.id) return;
                onSelectConversation(conv.id);
              }}
            >
              <div className="conversation-main">
                {renamingId === conv.id ? (
                  <input
                    ref={renameInputRef}
                    className="rename-input"
                    value={renameValue}
                    onChange={(e) => setRenameValue(e.target.value)}
                    onClick={(e) => e.stopPropagation()}
                    onBlur={commitRename}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault();
                        commitRename();
                      } else if (e.key === 'Escape') {
                        e.preventDefault();
                        cancelRename();
                      }
                    }}
                  />
                ) : (
                  <>
                    <div className="conversation-title">
                      {conv.title || 'New Conversation'}
                    </div>
                    <div className="conversation-meta">
                      {conv.message_count} mesaj
                    </div>
                  </>
                )}
              </div>
              {renamingId !== conv.id && (
                <div className="conversation-actions">
                  <button
                    className="icon-btn"
                    onClick={(e) => startRename(e, conv)}
                    aria-label="Yeniden adlandır"
                    title="Yeniden adlandır"
                  >
                    ✎
                  </button>
                  <button
                    className="icon-btn danger"
                    onClick={(e) => handleDelete(e, conv)}
                    aria-label="Sil"
                    title="Sil"
                  >
                    🗑
                  </button>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </aside>
  );
}
