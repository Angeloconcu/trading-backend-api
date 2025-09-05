from flask import Flask, render_template, request, jsonify
import yfinance as yf
import pandas as pd
import ta
from newsapi import NewsApiClient
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import os
import nltk

# --- Configurazione ---
# IMPORTANTE: Sostituisci 'LA_TUA_CHIAVE_API' con la tua chiave API di NewsAPI
NEWS_API_KEY = os.environ.get('NEWS_API_KEY', 'LA_TUA_CHIAVE_API')

app = Flask(__name__)

# Inizializza client
newsapi = NewsApiClient(api_key=NEWS_API_KEY)
sia = SentimentIntensityAnalyzer()

def get_fundamental_analysis(symbol):
    """
    Recupera notizie e calcola il sentiment generale.
    """
    if NEWS_API_KEY == 'LA_TUA_CHIAVE_API':
        return {
            'sentiment': 'Configurazione richiesta',
            'articles': [{'title': "La chiave API per NewsAPI non è stata impostata.", 'url': '#'}]
        }

    try:
        # Cerca notizie per il simbolo
        all_articles = newsapi.get_everything(q=symbol,
                                              language='it',
                                              sort_by='publishedAt',
                                              page_size=20)

        if not all_articles['articles']:
            return {'sentiment': 'Neutro', 'articles': []}

        sentiment_scores = []
        for article in all_articles['articles']:
            # Calcola il sentiment del titolo
            score = sia.polarity_scores(article['title'])['compound']
            sentiment_scores.append(score)

        # Calcola il sentiment medio
        avg_score = sum(sentiment_scores) / len(sentiment_scores)

        if avg_score >= 0.05:
            overall_sentiment = 'Positivo'
        elif avg_score <= -0.05:
            overall_sentiment = 'Negativo'
        else:
            overall_sentiment = 'Neutro'

        return {
            'sentiment': overall_sentiment,
            'articles': all_articles['articles'][:5] # Restituisce i primi 5 articoli
        }
    except Exception as e:
        # Gestisce errori comuni, come una chiave API invalida
        error_message = str(e)
        if 'apiKeyInvalid' in error_message or 'apiKeyMissing' in error_message:
             return {
                'sentiment': 'Errore API',
                'articles': [{'title': "Chiave API non valida o mancante. Controlla la configurazione.", 'url': '#'}]
            }
        return {'sentiment': 'Errore', 'articles': [{'title': f"Errore nel recupero notizie: {e}", 'url': '#'}]}


def generate_recommendation(tech_analysis, fund_analysis):
    """
    Genera una raccomandazione basata su un sistema a punteggio.
    """
    score = 0
    motivation = []

    # 1. RSI
    rsi = tech_analysis['rsi']
    if rsi < 30:
        score += 2
        motivation.append(f"RSI a {rsi:.2f} indica una condizione di ipervenduto (segnale di acquisto).")
    elif rsi > 70:
        score -= 2
        motivation.append(f"RSI a {rsi:.2f} indica una condizione di ipercomprato (segnale di vendita).")
    elif 30 <= rsi < 50:
        score += 0.5
        motivation.append(f"RSI a {rsi:.2f} è in territorio leggermente rialzista.")
    elif 50 < rsi <= 70:
        score -= 0.5
        motivation.append(f"RSI a {rsi:.2f} è in territorio leggermente ribassista.")

    # 2. MACD
    if tech_analysis['macd'] > tech_analysis['macd_signal']:
        score += 1.5
        motivation.append("La linea MACD ha incrociato sopra la sua linea di segnale (segnale rialzista).")
    else:
        score -= 1.5
        motivation.append("La linea MACD ha incrociato sotto la sua linea di segnale (segnale ribassista).")

    # 3. Bande di Bollinger
    if tech_analysis['last_price'] < tech_analysis['bb_low']:
        score += 1.5
        motivation.append("Il prezzo ha toccato o superato la banda di Bollinger inferiore (potenziale rimbalzo).")
    elif tech_analysis['last_price'] > tech_analysis['bb_high']:
        score -= 1.5
        motivation.append("Il prezzo ha toccato o superato la banda di Bollinger superiore (potenziale ritracciamento).")

    # 4. Medie Mobili
    if tech_analysis['last_price'] > tech_analysis['sma_20'] and tech_analysis['last_price'] > tech_analysis['ema_20']:
        score += 1
        motivation.append("Il prezzo è al di sopra delle principali medie mobili (segnale di trend rialzista).")
    elif tech_analysis['last_price'] < tech_analysis['sma_20'] and tech_analysis['last_price'] < tech_analysis['ema_20']:
        score -= 1
        motivation.append("Il prezzo è al di sotto delle principali medie mobili (segnale di trend ribassista).")

    # 5. Analisi Fondamentale
    sentiment = fund_analysis['sentiment']
    if sentiment == 'Positivo':
        score += 2
        motivation.append("Il sentiment delle notizie recenti è prevalentemente positivo.")
    elif sentiment == 'Negativo':
        score -= 2
        motivation.append("Il sentiment delle notizie recenti è prevalentemente negativo.")

    # Decisione finale
    if score >= 3.0:
        recommendation = "BUY (ACQUISTA)"
    elif score <= -3.0:
        recommendation = "SELL (VENDI)"
    else:
        recommendation = "WAIT (ATTENDI)"

    return {
        'recommendation': recommendation,
        'motivation': " ".join(motivation),
        'score': score
    }


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    data = request.get_json()
    symbol = data.get('symbol')

    if not symbol:
        return jsonify({'error': 'Il simbolo non può essere vuoto.'}), 400

    try:
        # Scarica i dati storici
        ticker = yf.Ticker(symbol)
        # Usiamo '1y' per avere dati sufficienti per gli indicatori
        hist_data = ticker.history(period="1y")

        if hist_data.empty:
            return jsonify({'error': f'Dati non trovati per il simbolo {symbol}. Controlla il simbolo e riprova (es. AAPL, BTC-USD, EURUSD=X).'}), 404

        # --- Calcolo Indicatori Tecnici ---

        # Medie Mobili
        hist_data['SMA_20'] = ta.trend.sma_indicator(hist_data['Close'], window=20)
        hist_data['EMA_20'] = ta.trend.ema_indicator(hist_data['Close'], window=20)

        # RSI
        hist_data['RSI'] = ta.momentum.rsi(hist_data['Close'], window=14)

        # MACD
        macd = ta.trend.MACD(hist_data['Close'])
        hist_data['MACD'] = macd.macd()
        hist_data['MACD_signal'] = macd.macd_signal()

        # Bande di Bollinger
        bollinger = ta.volatility.BollingerBands(hist_data['Close'], window=20, window_dev=2)
        hist_data['BB_high'] = bollinger.bollinger_hband()
        hist_data['BB_low'] = bollinger.bollinger_lband()

        # Prendiamo l'ultimo valore di ogni indicatore
        latest_data = hist_data.iloc[-1]

        technical_analysis = {
            'last_price': latest_data['Close'],
            'sma_20': latest_data['SMA_20'],
            'ema_20': latest_data['EMA_20'],
            'rsi': latest_data['RSI'],
            'macd': latest_data['MACD'],
            'macd_signal': latest_data['MACD_signal'],
            'bb_high': latest_data['BB_high'],
            'bb_low': latest_data['BB_low']
        }

        # --- Analisi Fondamentale (Notizie) ---
        fundamental_analysis = get_fundamental_analysis(symbol)

        # --- Generazione della Raccomandazione ---
        recommendation = generate_recommendation(technical_analysis, fundamental_analysis)

        return jsonify({
            'symbol': symbol,
            'recommendation_details': recommendation,
            'technical_analysis': technical_analysis,
            'fundamental_analysis': fundamental_analysis
        })

    except Exception as e:
        return jsonify({'error': f'Si è verificato un errore: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True)
