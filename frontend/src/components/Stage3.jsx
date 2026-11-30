import ReactMarkdown from 'react-markdown';
import rehypeHighlight from 'rehype-highlight';
import './Stage3.css';

const rehypePlugins = [rehypeHighlight];

export default function Stage3({ finalResponse }) {
  if (!finalResponse) {
    return null;
  }

  return (
    <div className="stage stage3">
      <h3 className="stage-title">Stage 3: Konseyin Final Yanıtı</h3>
      <div className="final-response">
        <div className="chairman-label">
          Başkan: {finalResponse.model.split('/')[1] || finalResponse.model}
        </div>
        <div className="final-text markdown-content">
          <ReactMarkdown rehypePlugins={rehypePlugins}>
            {finalResponse.response}
          </ReactMarkdown>
        </div>
      </div>
    </div>
  );
}
