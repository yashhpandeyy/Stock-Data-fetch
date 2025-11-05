
import yfinance as yf
from flask import Flask, render_template, request, Response
import pandas as pd
from io import StringIO
import uuid

app = Flask(__name__)

# A simple in-memory cache to hold CSV data across requests.
# This is suitable for a development environment.
data_cache = {}

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        ticker = request.form.get('ticker')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        interval = request.form.get('interval')

        if not all([ticker, start_date, end_date, interval]):
            return render_template('index.html', error="Please fill out all fields.")

        try:
            stock = yf.Ticker(ticker)
            # Set auto_adjust=False to get the 'Adj Close' column
            data = stock.history(start=start_date, end=end_date, interval=interval, auto_adjust=False)

            if data.empty:
                return render_template('index.html', error=f"No data found for ticker '{ticker}'. Please check the ticker symbol and date range.")

            # Select and reorder the columns to match Yahoo Finance
            data = data[['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume']]
            
            # Create a copy for formatting to avoid SettingWithCopyWarning
            formatted_data = data.copy()

            # Format the columns to two decimal places, and Volume as an integer
            for col in ['Open', 'High', 'Low', 'Close', 'Adj Close']:
                formatted_data[col] = formatted_data[col].map('{:,.2f}'.format)
            formatted_data['Volume'] = formatted_data['Volume'].map('{:,.0f}'.format)

            # Generate a unique ID to cache this specific data
            data_id = uuid.uuid4().hex
            
            # Store the original, unformatted data for the CSV download
            data_cache[data_id] = (data.to_csv(), ticker)

            # Render the page, passing the formatted data for the table and the unique ID for the download link
            return render_template('index.html', 
                                   data=formatted_data.to_html(classes='table table-striped'), 
                                   ticker=ticker,
                                   data_id=data_id)

        except Exception as e:
            return render_template('index.html', error=f"An error occurred: {e}")

    # This handles the initial page load (GET request)
    return render_template('index.html')

@app.route('/download_csv/<data_id>')
def download_csv(data_id):
    # Retrieve the data from the cache using the unique ID.
    # .pop() retrieves the data and removes it, so links are single-use.
    cached_data = data_cache.pop(data_id, None)

    if cached_data is None:
        return "No data to download, or the link has expired.", 404

    stock_data_csv, ticker = cached_data

    return Response(
        stock_data_csv,
        mimetype="text/csv",
        headers={"Content-disposition":
                 f"attachment; filename={ticker}_stock_data.csv"})

if __name__ == '__main__':
    app.run(debug=True)
