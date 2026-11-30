import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import rehypeHighlight from 'rehype-highlight';
import './Stage2.css';

const rehypePlugins = [rehypeHighlight];

function deAnonymizeText(text, labelToModel) {
  if (!labelToModel) return text;

  let result = text;
  Object.entries(labelToModel).forEach(([label, model]) => {
    const modelShortName = model.split('/')[1] || model;
    result = result.replace(new RegExp(label, 'g'), `**${modelShortName}**`);
  });
  return result;
}

export default function Stage2({ rankings, labelToModel, aggregateRankings }) {
  const [activeTab, setActiveTab] = useState(0);

  if (!rankings || rankings.length === 0) {
    return null;
  }

  const safeIndex = Math.min(activeTab, rankings.length - 1);

  return (
    <div className="stage stage2">
      <h3 className="stage-title">Stage 2: Eşler Arası Sıralama</h3>

      <h4>Ham Değerlendirmeler</h4>
      <p className="stage-description">
        Her model, diğer yanıtları anonim olarak (Response A, B, C...) değerlendirdi ve sıraladı.
        Aşağıda okunabilirlik için model isimleri <strong>kalın</strong> gösteriliyor, ancak
        orijinal değerlendirme anonim etiketlerle yapıldı.
      </p>

      <div className="tabs" role="tablist">
        {rankings.map((rank, index) => (
          <button
            key={index}
            role="tab"
            aria-selected={safeIndex === index}
            className={`tab ${safeIndex === index ? 'active' : ''}`}
            onClick={() => setActiveTab(index)}
          >
            {rank.model.split('/')[1] || rank.model}
          </button>
        ))}
      </div>

      <div className="tab-content">
        <div className="ranking-model">{rankings[safeIndex].model}</div>
        <div className="ranking-content markdown-content">
          <ReactMarkdown rehypePlugins={rehypePlugins}>
            {deAnonymizeText(rankings[safeIndex].ranking, labelToModel)}
          </ReactMarkdown>
        </div>

        {rankings[safeIndex].parsed_ranking &&
          rankings[safeIndex].parsed_ranking.length > 0 && (
            <div className="parsed-ranking">
              <strong>Çıkarılan Sıralama:</strong>
              <ol>
                {rankings[safeIndex].parsed_ranking.map((label, i) => (
                  <li key={i}>
                    {labelToModel && labelToModel[label]
                      ? labelToModel[label].split('/')[1] || labelToModel[label]
                      : label}
                  </li>
                ))}
              </ol>
            </div>
          )}
      </div>

      {aggregateRankings && aggregateRankings.length > 0 && (
        <div className="aggregate-rankings">
          <h4>Toplam Sıralama (Street Cred)</h4>
          <p className="stage-description">
            Tüm eş değerlendirmeleri birleştirilmiş sonuçlar (düşük skor daha iyi):
          </p>
          <div className="aggregate-list">
            {aggregateRankings.map((agg, index) => (
              <div key={index} className="aggregate-item">
                <span className="rank-position">#{index + 1}</span>
                <span className="rank-model">
                  {agg.model.split('/')[1] || agg.model}
                </span>
                <span className="rank-score">
                  Ort: {agg.average_rank.toFixed(2)}
                </span>
                <span className="rank-count">({agg.rankings_count} oy)</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
