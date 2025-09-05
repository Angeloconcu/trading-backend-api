document.addEventListener('DOMContentLoaded', () => {
    const analyzeBtn = document.getElementById('analyze-btn');
    const symbolInput = document.getElementById('symbol');
    const marketTypeSelect = document.getElementById('market-type');
    const recommendationDiv = document.getElementById('recommendation');
    const motivationDiv = document.getElementById('motivation');
    const resultContainer = document.getElementById('result-container');

    // Nascondi il contenitore dei risultati all'inizio
    resultContainer.style.display = 'none';

    analyzeBtn.addEventListener('click', () => {
        const symbol = symbolInput.value.trim().toUpperCase();
        const marketType = marketTypeSelect.value;

        if (!symbol) {
            alert('Per favore, inserisci un simbolo.');
            return;
        }

        // Mostra un messaggio di caricamento
        recommendationDiv.innerText = 'Analisi in corso...';
        motivationDiv.innerHTML = ''; // Pulisci la motivazione precedente
        resultContainer.style.display = 'block';

        fetch('/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ symbol: symbol, market: marketType }),
        })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                recommendationDiv.innerText = 'Errore';
                recommendationDiv.style.color = 'red';
                motivationDiv.innerText = data.error;
            } else {
                // --- Visualizzazione Raccomandazione ---
                const details = data.recommendation_details;
                recommendationDiv.innerText = details.recommendation;

                // Cambia colore in base alla raccomandazione
                if (details.recommendation.includes('BUY')) {
                    recommendationDiv.style.color = 'green';
                } else if (details.recommendation.includes('SELL')) {
                    recommendationDiv.style.color = 'red';
                } else {
                    recommendationDiv.style.color = 'orange';
                }

                motivationDiv.innerHTML = `
                    <p><strong>Motivazione:</strong> ${details.motivation}</p>
                    <p><strong>Punteggio calcolato:</strong> ${details.score.toFixed(2)}</p>
                    <button id="toggle-details">Mostra/Nascondi Dettagli</button>
                    <div id="details-container" style="display:none; margin-top: 15px;">
                        <!-- Qui verranno inseriti i dettagli -->
                    </div>
                `;

                // --- Inserimento Dettagli Nascosti ---
                const detailsContainer = document.getElementById('details-container');
                const tech = data.technical_analysis;
                const fund = data.fundamental_analysis;
                const format = (num) => num ? num.toFixed(2) : 'N/A';

                let articlesHtml = fund.articles.map(article =>
                    `<li><a href="${article.url}" target="_blank">${article.title}</a></li>`
                ).join('');

                detailsContainer.innerHTML = `
                    <hr>
                    <h3>Indicatori Tecnici</h3>
                    <strong>Prezzo Corrente:</strong> ${format(tech.last_price)}<br>
                    <strong>RSI (14):</strong> ${format(tech.rsi)}<br>
                    <strong>Medie Mobili (20):</strong> SMA: ${format(tech.sma_20)} | EMA: ${format(tech.ema_20)}<br>
                    <strong>MACD:</strong> Valore: ${format(tech.macd)} | Segnale: ${format(tech.macd_signal)}<br>
                    <strong>Bande di Bollinger:</strong> Superiore: ${format(tech.bb_high)} | Inferiore: ${format(tech.bb_low)}<br>
                    <hr>
                    <h3>Analisi Fondamentale (Notizie)</h3>
                    <strong>Sentiment Generale:</strong> ${fund.sentiment}<br>
                    <strong>Ultime Notizie:</strong>
                    <ul>${articlesHtml}</ul>
                `;

                // --- Logica per il bottone Mostra/Nascondi ---
                document.getElementById('toggle-details').addEventListener('click', () => {
                    const container = document.getElementById('details-container');
                    if (container.style.display === 'none') {
                        container.style.display = 'block';
                    } else {
                        container.style.display = 'none';
                    }
                });
            }
        })
        .catch(error => {
            console.error('Errore nella chiamata API:', error);
            recommendationDiv.innerText = 'Errore di Comunicazione';
            recommendationDiv.style.color = 'red';
            motivationDiv.innerText = 'Impossibile comunicare con il server. Controlla la console per i dettagli.';
        });
    });
});
