import { useState, useEffect, useRef, useCallback } from 'react';
import Sidebar from './components/Sidebar';
import ChatInterface from './components/ChatInterface';
import Toast from './components/Toast';
import { api } from './api';
import './App.css';

function App() {
  const [conversations, setConversations] = useState([]);
  const [currentConversationId, setCurrentConversationId] = useState(null);
  const [currentConversation, setCurrentConversation] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [toasts, setToasts] = useState([]);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const abortRef = useRef(null);

  const pushToast = useCallback((toast) => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, ...toast }]);
  }, []);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const reportError = useCallback(
    (err, fallback = 'Bir şeyler ters gitti') => {
      const message = err?.message || fallback;
      pushToast({ type: 'error', title: 'Hata', message, duration: 7000 });
      console.error(err);
    },
    [pushToast]
  );

  const loadConversations = useCallback(async () => {
    try {
      const convs = await api.listConversations();
      setConversations(convs);
    } catch (error) {
      reportError(error, 'Konuşmalar yüklenemedi');
    }
  }, [reportError]);

  useEffect(() => {
    let cancelled = false;
    api.listConversations().then(
      (convs) => {
        if (!cancelled) setConversations(convs);
      },
      (err) => {
        if (!cancelled) reportError(err, 'Konuşmalar yüklenemedi');
      }
    );
    return () => {
      cancelled = true;
    };
  }, [reportError]);

  useEffect(() => {
    if (!currentConversationId) {
      return;
    }
    let cancelled = false;
    api.getConversation(currentConversationId).then(
      (conv) => {
        if (!cancelled) setCurrentConversation(conv);
      },
      (err) => {
        if (!cancelled) reportError(err, 'Konuşma yüklenemedi');
      }
    );
    return () => {
      cancelled = true;
    };
  }, [currentConversationId, reportError]);

  const handleNewConversation = async () => {
    try {
      const newConv = await api.createConversation();
      setConversations((prev) => [
        {
          id: newConv.id,
          created_at: newConv.created_at,
          title: newConv.title || 'New Conversation',
          message_count: 0,
        },
        ...prev,
      ]);
      setCurrentConversationId(newConv.id);
      setSidebarOpen(false);
    } catch (error) {
      reportError(error, 'Yeni konuşma oluşturulamadı');
    }
  };

  const handleSelectConversation = (id) => {
    setCurrentConversationId(id);
    setSidebarOpen(false);
  };

  const handleDeleteConversation = async (id) => {
    try {
      await api.deleteConversation(id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (currentConversationId === id) {
        setCurrentConversationId(null);
        setCurrentConversation(null);
      }
      pushToast({ type: 'success', message: 'Konuşma silindi' });
    } catch (error) {
      reportError(error, 'Konuşma silinemedi');
    }
  };

  const handleRenameConversation = async (id, title) => {
    try {
      await api.renameConversation(id, title);
      setConversations((prev) =>
        prev.map((c) => (c.id === id ? { ...c, title } : c))
      );
      setCurrentConversation((prev) =>
        prev && prev.id === id ? { ...prev, title } : prev
      );
    } catch (error) {
      reportError(error, 'Yeniden adlandırma başarısız');
    }
  };

  const handleCancel = () => {
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
    }
  };

  const handleSendMessage = async (content) => {
    if (!currentConversationId) return;

    const controller = new AbortController();
    abortRef.current = controller;
    setIsLoading(true);

    const userMessage = { role: 'user', content };
    const assistantMessage = {
      role: 'assistant',
      stage1: null,
      stage2: null,
      stage3: null,
      metadata: null,
      loading: { stage1: false, stage2: false, stage3: false },
    };

    setCurrentConversation((prev) => ({
      ...prev,
      messages: [...prev.messages, userMessage, assistantMessage],
    }));

    const updateLastMessage = (updater) => {
      setCurrentConversation((prev) => {
        if (!prev) return prev;
        const messages = [...prev.messages];
        const lastMsg = { ...messages[messages.length - 1] };
        updater(lastMsg);
        messages[messages.length - 1] = lastMsg;
        return { ...prev, messages };
      });
    };

    try {
      await api.sendMessageStream(
        currentConversationId,
        content,
        (eventType, event) => {
          switch (eventType) {
            case 'stage1_start':
              updateLastMessage((m) => {
                m.loading = { ...m.loading, stage1: true };
              });
              break;
            case 'stage1_complete':
              updateLastMessage((m) => {
                m.stage1 = event.data;
                m.loading = { ...m.loading, stage1: false };
              });
              break;
            case 'stage2_start':
              updateLastMessage((m) => {
                m.loading = { ...m.loading, stage2: true };
              });
              break;
            case 'stage2_complete':
              updateLastMessage((m) => {
                m.stage2 = event.data;
                m.metadata = event.metadata;
                m.loading = { ...m.loading, stage2: false };
              });
              break;
            case 'stage3_start':
              updateLastMessage((m) => {
                m.loading = { ...m.loading, stage3: true };
              });
              break;
            case 'stage3_complete':
              updateLastMessage((m) => {
                m.stage3 = event.data;
                m.loading = { ...m.loading, stage3: false };
              });
              break;
            case 'title_complete':
              loadConversations();
              if (event.data?.title) {
                setCurrentConversation((prev) =>
                  prev ? { ...prev, title: event.data.title } : prev
                );
              }
              break;
            case 'complete':
              loadConversations();
              setIsLoading(false);
              abortRef.current = null;
              break;
            case 'aborted':
              setIsLoading(false);
              abortRef.current = null;
              pushToast({
                type: 'info',
                message: 'İstek durduruldu',
                duration: 3000,
              });
              break;
            case 'error':
              setIsLoading(false);
              abortRef.current = null;
              pushToast({
                type: 'error',
                title: 'Sunucu hatası',
                message: event.message || 'Bilinmeyen hata',
                duration: 8000,
              });
              break;
            default:
              console.log('Bilinmeyen event:', eventType);
          }
        },
        controller.signal
      );
    } catch (error) {
      if (error.name !== 'AbortError') {
        reportError(error, 'Mesaj gönderilemedi');
        setCurrentConversation((prev) =>
          prev ? { ...prev, messages: prev.messages.slice(0, -2) } : prev
        );
      }
      setIsLoading(false);
      abortRef.current = null;
    }
  };

  return (
    <div className="app">
      <div className="mobile-topbar">
        <button
          className="mobile-menu-btn"
          onClick={() => setSidebarOpen(true)}
          aria-label="Menüyü aç"
        >
          ☰
        </button>
        <h1>LLM Council</h1>
      </div>

      <div
        className={`sidebar-backdrop ${sidebarOpen ? 'open' : ''}`}
        onClick={() => setSidebarOpen(false)}
      />

      <Sidebar
        conversations={conversations}
        currentConversationId={currentConversationId}
        onSelectConversation={handleSelectConversation}
        onNewConversation={handleNewConversation}
        onDeleteConversation={handleDeleteConversation}
        onRenameConversation={handleRenameConversation}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <ChatInterface
        conversation={currentConversation}
        onSendMessage={handleSendMessage}
        onCancel={handleCancel}
        isLoading={isLoading}
      />

      <Toast toasts={toasts} onDismiss={dismissToast} />
    </div>
  );
}

export default App;
