const STOCKS = [
  { symbol: "QQQ", name: "Invesco QQQ Trust", price: 478.32, change: +2.41, pct: +0.51 },
  { symbol: "SPY", name: "SPDR S&P 500 ETF", price: 582.15, change: -1.83, pct: -0.31 },
  { symbol: "AAPL", name: "Apple Inc.", price: 212.67, change: +3.22, pct: +1.54 },
  { symbol: "NVDA", name: "NVIDIA Corp.", price: 138.95, change: -0.87, pct: -0.62 },
  { symbol: "TSLA", name: "Tesla Inc.", price: 248.50, change: +5.30, pct: +2.18 },
  { symbol: "BND", name: "Vanguard Total Bond", price: 72.11, change: +0.04, pct: +0.06 },
];

function randomBars(n, trend) {
  const bars = [];
  let v = 50;
  for (let i = 0; i < n; i++) {
    v += (Math.random() - 0.5) * 12 + trend * 0.8;
    v = Math.max(8, Math.min(100, v));
    bars.push(v);
  }
  return bars;
}

export default function StockDashboard() {
  return (
    <div className="stock-grid">
      {STOCKS.map((stock) => {
        const isUp = stock.change >= 0;
        const bars = randomBars(28, isUp ? 0.4 : -0.4);
        return (
          <div className="stock-card" key={stock.symbol}>
            <div className="stock-card-header">
              <div>
                <div className="stock-symbol">{stock.symbol}</div>
                <div className="stock-name">{stock.name}</div>
              </div>
              <div>
                <div className="stock-price">${stock.price.toFixed(2)}</div>
                <div className={`stock-change ${isUp ? "up" : "down"}`}>
                  {isUp ? "+" : ""}{stock.change.toFixed(2)} ({stock.pct.toFixed(2)}%)
                </div>
              </div>
            </div>
            <div className="sparkline">
              {bars.map((h, i) => (
                <div
                  key={i}
                  className={`sparkline-bar ${isUp ? "up" : "down"}`}
                  style={{ height: `${h}%` }}
                />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
