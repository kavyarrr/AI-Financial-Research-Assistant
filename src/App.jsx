import React, { useState, useEffect, useRef } from 'react'
import { 
  Search, 
  Building2, 
  Activity, 
  Newspaper, 
  MessageSquare, 
  CheckCircle2, 
  AlertTriangle, 
  HelpCircle, 
  Send, 
  Globe, 
  ShieldAlert, 
  ChevronDown, 
  ChevronUp,
  X
} from 'lucide-react'

// Helper to format currency values cleanly
const formatCurrency = (val, currency = "USD") => {
  if (val === undefined || val === null) return "N/A"
  try {
    const num = parseFloat(val)
    let symbol = "$"
    if (currency === "INR") symbol = "₹"
    else if (currency === "EUR") symbol = "€"
    else if (currency === "GBP") symbol = "£"
    
    if (num >= 1e12) return `${symbol}${(num / 1e12).toFixed(2)}T`
    if (num >= 1e9) return `${symbol}${(num / 1e9).toFixed(2)}B`
    if (num >= 1e6) return `${symbol}${(num / 1e6).toFixed(2)}M`
    return `${symbol}${num.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
  } catch (e) {
    return String(val)
  }
}

// Format Date string into Short Month-Year e.g., "Jun 25"
const formatDateLabel = (dateStr) => {
  try {
    const date = new Date(dateStr)
    return date.toLocaleDateString('en-US', { month: 'short', year: '2-digit' })
  } catch (e) {
    return dateStr
  }
}

// Inline Markdown Parser to convert **bold**, ### headings, and list lines into React elements
const renderFormattedLine = (line) => {
  if (!line || !line.trim()) return null
  
  const trimmedOrig = line.trim()
  
  let isHeading = false
  let cleanLine = trimmedOrig
  
  // 1. Detect and strip headings (###, ##, #)
  if (cleanLine.startsWith('###')) {
    isHeading = true
    cleanLine = cleanLine.substring(3).trim()
  } else if (cleanLine.startsWith('##')) {
    isHeading = true
    cleanLine = cleanLine.substring(2).trim()
  } else if (cleanLine.startsWith('#')) {
    isHeading = true
    cleanLine = cleanLine.substring(1).trim()
  }
  
  // 2. Detect and strip list markers (•, -, *, or numbered list 1.)
  // We only match list markers that are followed by spaces to avoid stripping bold markers (**bold**)
  let isListItem = false
  const listMarkerRegex = /^(?:[•-]\s*|\*\s+|[0-9]+\.\s+)/
  if (!isHeading && listMarkerRegex.test(cleanLine)) {
    isListItem = true
    cleanLine = cleanLine.replace(listMarkerRegex, '').trim()
  }
  
  // 3. Clean up any trailing/leading double/single asterisks or underscores from the line
  // ONLY if they are unbalanced (i.e. if we have an odd count of double or single markers)
  const countDouble = (cleanLine.match(/\*\*/g) || []).length
  const cleanForSingle = cleanLine.replace(/\*\*/g, '')
  const countSingle = (cleanForSingle.match(/[*_]/g) || []).length
  
  if (countDouble % 2 !== 0 || countSingle % 2 !== 0) {
    cleanLine = cleanLine.replace(/^[*_]+|[*_]+$/g, '').trim()
  }

  if (!cleanLine) return null

  // 4. Parse inline bold (**bold**) and italic (*italic*) text
  const boldParts = cleanLine.split(/\*\*([^*]+)\*\*/g)
  const content = boldParts.map((part, i) => {
    if (i % 2 === 1) {
      return <strong key={i} className="font-bold text-white">{part}</strong>
    }
    // For non-bold parts, split by single * for italics
    const italicParts = part.split(/\*([^*]+)\*/g)
    if (italicParts.length > 1) {
      return italicParts.map((ip, j) => {
        if (j % 2 === 1) {
          return <em key={j} className="italic text-gray-300">{ip}</em>
        }
        return ip
      })
    }
    return part
  })

  if (isHeading) {
    return <h4 className="heading-custom">{content}</h4>
  }
  if (isListItem) {
    return <li className="list-item-custom">{content}</li>
  }
  return <p className="paragraph-custom">{content}</p>
}

// Simple Custom Interactive SVG Chart Component
const SVGAreaChart = ({ data, currency }) => {
  const [hoverIndex, setHoverIndex] = useState(null)
  const svgRef = useRef(null)

  if (!data || data.length === 0) {
    return <div className="text-center py-8 text-gray-400 font-medium">No price history available.</div>
  }

  // Dimension setup
  const width = 800
  const height = 300
  const paddingLeft = 60
  const paddingRight = 20
  const paddingTop = 20
  const paddingBottom = 40

  const chartWidth = width - paddingLeft - paddingRight
  const chartHeight = height - paddingTop - paddingBottom

  // Get boundaries
  const prices = data.map(d => d.close)
  const minPrice = Math.min(...prices) * 0.98 // 2% padding
  const maxPrice = Math.max(...prices) * 1.02 // 2% padding
  const priceRange = maxPrice - minPrice

  // Coordinate conversion
  const getX = (index) => paddingLeft + (index / (data.length - 1)) * chartWidth
  const getY = (price) => height - paddingBottom - ((price - minPrice) / priceRange) * chartHeight

  // Generate Path D strings
  const points = data.map((d, i) => `${getX(i)},${getY(d.close)}`)
  const linePath = `M ${points.join(' L ')}`
  const areaPath = `${linePath} L ${getX(points.length - 1)},${height - paddingBottom} L ${getX(0)},${height - paddingBottom} Z`

  // Handle Mouse Hover
  const handleMouseMove = (e) => {
    if (!svgRef.current) return
    const rect = svgRef.current.getBoundingClientRect()
    const mouseX = e.clientX - rect.left
    const percentX = (mouseX - paddingLeft) / (rect.width * (chartWidth / width))
    const index = Math.round(percentX * (data.length - 1))
    
    if (index >= 0 && index < data.length) {
      setHoverIndex(index)
    } else {
      setHoverIndex(null)
    }
  }

  // Draw simple Y-axis gridlines
  const gridCount = 5
  const gridLines = Array.from({ length: gridCount }).map((_, i) => {
    const val = minPrice + (priceRange / (gridCount - 1)) * i
    const y = getY(val)
    return { val, y }
  })

  // Horizontal X-axis date timeline labels indices (Start, 25%, 50%, 75%, End)
  const labelIndices = [
    0,
    Math.floor(data.length * 0.25),
    Math.floor(data.length * 0.5),
    Math.floor(data.length * 0.75),
    data.length - 1
  ].filter(idx => idx >= 0 && idx < data.length)

  // Selected hover point details
  const hoveredPoint = hoverIndex !== null ? data[hoverIndex] : null

  return (
    <div className="w-full flex flex-col gap-4">
      {hoveredPoint && (
        <div className="flex gap-4 items-center bg-[rgba(59,130,246,0.08)] border border-[rgba(59,130,246,0.2)] rounded-lg px-3 py-1.5 self-start text-sm">
          <span className="font-semibold text-blue-400">📅 Date: {hoveredPoint.date}</span>
          <span className="text-gray-600">|</span>
          <span className="font-bold text-emerald-400">💰 Price: {formatCurrency(hoveredPoint.close, currency)}</span>
        </div>
      )}
      <svg 
        ref={svgRef}
        viewBox={`0 0 ${width} ${height}`} 
        className="w-full h-auto bg-[rgba(255,255,255,0.01)] border border-[rgba(255,255,255,0.03)] rounded-xl overflow-visible cursor-crosshair"
        onMouseMove={handleMouseMove}
        onMouseLeave={() => setHoverIndex(null)}
      >
        <defs>
          <linearGradient id="chartAreaGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#3B82F6" stopOpacity="0.25"/>
            <stop offset="100%" stopColor="#3B82F6" stopOpacity="0.0"/>
          </linearGradient>
        </defs>

        {/* Gridlines */}
        {gridLines.map((line, idx) => (
          <g key={idx}>
            <line 
              x1={paddingLeft} 
              y1={line.y} 
              x2={width - paddingRight} 
              y2={line.y} 
              stroke="rgba(255,255,255,0.03)" 
              strokeWidth="1"
            />
            <text 
              x={paddingLeft - 10} 
              y={line.y + 3} 
              fill="#6B7280" 
              fontSize="10" 
              textAnchor="end"
              fontFamily="var(--font-body)"
            >
              {formatCurrency(line.val, currency)}
            </text>
          </g>
        ))}

        {/* Area fill */}
        <path d={areaPath} fill="url(#chartAreaGradient)" />

        {/* Closing price line */}
        <path 
          d={linePath} 
          fill="none" 
          stroke="#3B82F6" 
          strokeWidth="2.5" 
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Timeline X-Axis Date Labels */}
        {labelIndices.map((idx) => {
          const point = data[idx]
          return (
            <g key={idx}>
              <line 
                x1={getX(idx)} 
                y1={height - paddingBottom} 
                x2={getX(idx)} 
                y2={height - paddingBottom + 5} 
                stroke="rgba(255,255,255,0.12)" 
                strokeWidth="1"
              />
              <text 
                x={getX(idx)} 
                y={height - paddingBottom + 18} 
                fill="#6B7280" 
                fontSize="10" 
                textAnchor="middle"
                fontFamily="var(--font-body)"
              >
                {formatDateLabel(point.date)}
              </text>
            </g>
          )
        })}

        {/* Hover Line and Point indicators */}
        {hoverIndex !== null && (
          <g>
            <line 
              x1={getX(hoverIndex)} 
              y1={paddingTop} 
              x2={getX(hoverIndex)} 
              y2={height - paddingBottom} 
              stroke="rgba(59,130,246,0.3)" 
              strokeDasharray="4"
            />
            <circle 
              cx={getX(hoverIndex)} 
              cy={getY(hoveredPoint.close)} 
              r="6" 
              fill="#3B82F6" 
              stroke="#FFFFFF" 
              strokeWidth="2"
            />
          </g>
        )}
      </svg>
    </div>
  )
}

// Styled Q&A Component resolving statuses beautifully without raw text emojis
const QACard = ({ question, statusData }) => {
  if (!statusData) return null
  const { status, title, text } = statusData
  
  let Icon = HelpCircle
  let cardClass = "status-neutral"
  
  if (status === 'success') {
    Icon = CheckCircle2
    cardClass = "status-success"
  } else if (status === 'warning') {
    Icon = AlertTriangle
    cardClass = "status-warning"
  } else if (status === 'danger') {
    Icon = ShieldAlert
    cardClass = "status-danger"
  }

  return (
    <div className={`qa-card ${cardClass}`}>
      <div className="qa-card-header">
        <span className="qa-question">{question}</span>
        <span className={`status-badge ${status}`}>
          <Icon size={12} />
          {title}
        </span>
      </div>
      <p className="qa-answer">{text}</p>
    </div>
  )
}

export default function App() {
  const [hasStarted, setHasStarted] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [isSearching, setIsSearching] = useState(false)
  const [searchResults, setSearchResults] = useState([])
  const [showMultiMatch, setShowMultiMatch] = useState(false)
  
  const [selectedTicker, setSelectedTicker] = useState('')
  const [companyName, setCompanyName] = useState('')
  const [stockData, setStockData] = useState(null)
  const [chartHistory, setChartHistory] = useState([])
  const [isLoadingStock, setIsLoadingStock] = useState(false)
  
  const [activeTab, setActiveTab] = useState('profile')
  const [chatHistory, setChatHistory] = useState([])
  const [chatInput, setChatInput] = useState('')
  const [isSendingChat, setIsSendingChat] = useState(false)
  const [showAdvancedProof, setShowAdvancedProof] = useState(false)
  
  const chatBottomRef = useRef(null)

  // Scroll to bottom of chat when history updates
  useEffect(() => {
    if (chatBottomRef.current) {
      chatBottomRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [chatHistory])

  // Execute Search resolution from Landing Page
  const handleLandingSearchSubmit = async (e) => {
    e.preventDefault()
    if (!searchQuery.trim()) return

    setIsSearching(true)
    setShowMultiMatch(false)
    setSearchResults([])

    try {
      const res = await fetch(`/api/search?query=${encodeURIComponent(searchQuery.trim())}`)
      const data = await res.json()
      
      const results = data.results || []
      if (results.length === 0) {
        const uppercaseTicker = searchQuery.trim().toUpperCase()
        handleLandingSelect(uppercaseTicker, uppercaseTicker)
      } else if (results.length === 1) {
        handleLandingSelect(results[0].symbol, results[0].name)
      } else {
        setSearchResults(results)
        setShowMultiMatch(true)
      }
    } catch (err) {
      console.error("Search failed:", err)
      const uppercaseTicker = searchQuery.trim().toUpperCase()
      handleLandingSelect(uppercaseTicker, uppercaseTicker)
    } finally {
      setIsSearching(false)
    }
  }

  // Handle Select click from landing page
  const handleLandingSelect = (ticker, name) => {
    setHasStarted(true)
    handleSelectTicker(ticker, name)
  }

  // Execute Search resolution from Dashboard Sidebar
  const handleSidebarSearchSubmit = async (e) => {
    e.preventDefault()
    if (!searchQuery.trim()) return

    setIsSearching(true)
    setShowMultiMatch(false)
    setSearchResults([])

    try {
      const res = await fetch(`/api/search?query=${encodeURIComponent(searchQuery.trim())}`)
      const data = await res.json()
      
      const results = data.results || []
      if (results.length === 0) {
        const uppercaseTicker = searchQuery.trim().toUpperCase()
        handleSelectTicker(uppercaseTicker, uppercaseTicker)
      } else if (results.length === 1) {
        handleSelectTicker(results[0].symbol, results[0].name)
      } else {
        setSearchResults(results)
        setShowMultiMatch(true)
      }
    } catch (err) {
      console.error("Search failed:", err)
      const uppercaseTicker = searchQuery.trim().toUpperCase()
      handleSelectTicker(uppercaseTicker, uppercaseTicker)
    } finally {
      setIsSearching(false)
    }
  }

  // Handle ticker selection
  const handleSelectTicker = async (ticker, name) => {
    setSelectedTicker(ticker)
    setCompanyName(name)
    setShowMultiMatch(false)
    setIsLoadingStock(true)
    setStockData(null)
    setChartHistory([])
    setChatHistory([])
    setActiveTab('profile')

    try {
      const pipelineRes = await fetch(`/api/stock/${ticker}`)
      if (!pipelineRes.ok) {
        throw new Error("Failed to load stock pipeline")
      }
      const pipelineData = await pipelineRes.json()
      setStockData(pipelineData)
      setCompanyName(pipelineData.profile.company_name || name)

      const historyRes = await fetch(`/api/history/${ticker}`)
      if (historyRes.ok) {
        const historyData = await historyRes.json()
        setChartHistory(historyData.history || [])
      }
    } catch (err) {
      console.error(err)
      setStockData({ error: "Failed to load stock data pipeline. Verify ticker is correct." })
    } finally {
      setIsLoadingStock(false)
    }
  }

  // Trigger Chatbot message
  const handleSendMessage = async (msgText) => {
    const textToSend = msgText || chatInput
    if (!textToSend.trim() || !stockData || isSendingChat) return

    const userMessage = { role: 'user', content: textToSend }
    const updatedHistory = [...chatHistory, userMessage]
    
    setChatHistory(updatedHistory)
    if (!msgText) setChatInput('')
    setIsSendingChat(true)

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          messages: updatedHistory,
          ticker: selectedTicker,
          profile: stockData.profile,
          technicals: stockData.technicals,
          news: stockData.news
        })
      })

      const data = await res.json()
      setChatHistory([...updatedHistory, { role: 'assistant', content: data.response }])
    } catch (err) {
      console.error("Chat failure:", err)
      setChatHistory([...updatedHistory, { role: 'assistant', content: "Error: Chatbot connection failed." }])
    } finally {
      setIsSendingChat(false)
    }
  }

  // --- STRUCTURED HEALTH SIGNALS GENERATION (NO RAW TEXT EMOJIS) ---
  
  const getQ1Signal = () => {
    if (!stockData) return null
    const trend = stockData.technicals.overall_trend || ""
    if (trend.includes("Bullish") || trend.includes("Positive") || trend.includes("Recovering")) {
      return {
        status: "success",
        title: "Rising",
        text: "The stock price has been trending upward over the past several months, showing strong market confidence and positive momentum."
      }
    } else if (trend.includes("Bearish") || trend.includes("Cautious") || trend.includes("Weakening")) {
      return {
        status: "danger",
        title: "Falling",
        text: "The stock price is currently in a downward trend. Selloffs have been outpacing buying activity recently."
      }
    }
    return {
      status: "neutral",
      title: "Sideways",
      text: "The stock price is holding steady in a flat consolidation range without a strong upward or downward direction."
    }
  }

  const getQ2Signal = () => {
    if (!stockData) return null
    const rsi = parseFloat(stockData.technicals.rsi) || 50.0
    if (rsi <= 35) {
      return {
        status: "success",
        title: "On Sale",
        text: "The stock has been heavily sold recently. Historically, this means the price is temporarily beaten down and could represent a good value purchase."
      }
    } else if (rsi >= 65) {
      return {
        status: "danger",
        title: "Expensive",
        text: "Investors have been buying the stock rapidly, pushing prices up fast. Buying right now carries a higher risk because it is trading at a premium."
      }
    }
    return {
      status: "neutral",
      title: "Fair Price",
      text: "The stock is trading at a normal price level. Buyer interest and selling activity are balanced."
    }
  }

  const getQ3Signal = () => {
    if (!stockData) return null
    const priceVsSMA = stockData.technicals.price_vs_sma200 || ""
    if (priceVsSMA.includes("Above")) {
      return {
        status: "success",
        title: "Above Average",
        text: "The price is trading higher than its 200-day long-term average, showing healthy, sustained long-term growth and investor support."
      }
    }
    return {
      status: "warning",
      title: "Below Average",
      text: "The stock is trading lower than its 200-day average. This is historically a sign of weakness and warns that a recovery may take time."
    }
  }

  const getQ4Signal = () => {
    if (!stockData) return null
    let posCount = 0
    let negCount = 0
    const posWords = ['buy', 'bull', 'grow', 'rise', 'soar', 'beat', 'up', 'gain', 'positive', 'rally', 'breakout', 'strong', 'upgrade']
    const negWords = ['sell', 'bear', 'drop', 'fall', 'decline', 'down', 'loss', 'negative', 'lawsuit', 'risk', 'warn', 'weak', 'downgrade']
    
    stockData.news.forEach(art => {
      const txt = (art.headline + " " + art.summary).toLowerCase()
      posWords.forEach(w => { if (txt.includes(w)) posCount++ })
      negWords.forEach(w => { if (txt.includes(w)) negCount++ })
    })

    if (posCount > negCount + 1) {
      return {
        status: "success",
        title: "Optimistic",
        text: "Recent news articles are optimistic, highlighting growth, upgrades, or strong performance, helping drive buying confidence."
      }
    } else if (negCount > posCount + 1) {
      return {
        status: "danger",
        title: "Cautious",
        text: "Recent headlines highlight worries, downgrades, or challenges, which may weigh down investor interest."
      }
    }
    return {
      status: "neutral",
      title: "Mixed Tone",
      text: "Recent news is a balanced mix of growth updates and caution, without a clear consensus."
    }
  }

  const getQ5Signal = () => {
    if (!stockData) return null
    const cash = stockData.profile.total_cash
    const debt = stockData.profile.total_debt
    const curr = stockData.profile.currency || "USD"

    if (cash === null || debt === null) {
      return {
        status: "neutral",
        title: "Unavailable",
        text: "The company's exact cash and debt figures are not reported in standard formats on record (common for certain banks and international entities)."
      }
    }
    
    const cashDisp = formatCurrency(cash, curr)
    const debtDisp = formatCurrency(debt, curr)

    if (cash > debt) {
      return {
        status: "success",
        title: "Stable Balance",
        text: `The company has more cash (${cashDisp}) than total debt (${debtDisp}). This means they have a strong safety net and are highly unlikely to face bankruptcy.`
      }
    } else if (cash * 2 > debt) {
      return {
        status: "warning",
        title: "Moderate Debt",
        text: `The company's debt (${debtDisp}) exceeds its immediate cash reserves (${cashDisp}). However, they hold a reasonable amount of cash relative to their size.`
      }
    }
    return {
      status: "danger",
      title: "High Debt Risk",
      text: `The company's debt (${debtDisp}) is more than double its current cash reserves (${cashDisp}). This represents a higher risk because they are relying heavily on borrowed money.`
    }
  }

  const getQ6Signal = () => {
    if (!stockData) return null
    const rev_growth = stockData.profile.revenue_growth
    if (rev_growth === null || rev_growth === undefined) {
      return {
        status: "neutral",
        title: "No Growth Data",
        text: "Quarterly revenue growth stats are not currently available for this stock."
      }
    }
    const growth = parseFloat(rev_growth)
    const growthPct = growth * 100
    if (growthPct > 15) {
      return {
        status: "success",
        title: "Rapid Growth",
        text: `The company's quarterly revenue grew by ${growthPct.toFixed(1)}% compared to the same period last year. This is a strong sign of product demand and business expansion.`
      }
    } else if (growthPct > 0) {
      return {
        status: "success",
        title: "Steady Growth",
        text: `The company is expanding at a steady rate of ${growthPct.toFixed(1)}% revenue growth year-over-year. This shows positive, stable business momentum.`
      }
    } else if (growthPct > -10) {
      return {
        status: "warning",
        title: "Slight Decline",
        text: `Revenues shrank by ${Math.abs(growthPct).toFixed(1)}% compared to last year. The company is facing minor headwinds or sales slowdown.`
      }
    }
    return {
      status: "danger",
      title: "Shrinking Sales",
      text: `Revenues declined significantly by ${Math.abs(growthPct).toFixed(1)}% compared to last year. This is a warning sign that they are losing customers or market share.`
    }
  }

  const getQ7Signal = () => {
    if (!stockData) return null
    const sent = stockData.profile.insider_sentiment
    if (sent === "Net Buying") {
      return {
        status: "success",
        title: "Net Buying",
        text: "The company's own executives and board members have been buying more shares than they are selling recently. This shows they believe the stock is undervalued."
      }
    } else if (sent === "Net Selling") {
      return {
        status: "danger",
        title: "Net Selling",
        text: "Company executives have been selling their shares on net. While insiders sell for many reasons, consistent selling can sometimes suggest they feel growth is slowing."
      }
    } else if (sent === "Neutral / Mixed") {
      return {
        status: "neutral",
        title: "Balanced Trades",
        text: "Insider transactions are balanced with a mix of buying and selling, showing no strong directional consensus among corporate leaders."
      }
    }
    return {
      status: "neutral",
      title: "No Trades",
      text: "No significant insider trades have been filed or recorded for this company in the last few months."
    }
  }

  const getQ8Signal = () => {
    if (!stockData) return null
    const key = String(stockData.profile.recommendation).toLowerCase().replace("_", " ")
    if (key.includes("buy") || key.includes("outperform")) {
      return {
        status: "success",
        title: `Buy Rating`,
        text: `Wall Street rating is '${key.toUpperCase()}'. Most professional financial analysts covering this stock believe it has strong growth potential and is a good purchase.`
      }
    } else if (key.includes("hold")) {
      return {
        status: "neutral",
        title: "Hold Rating",
        text: "Experts suggest holding onto the stock if you already own it, but waiting for a better price or more updates before buying new shares."
      }
    } else if (key.includes("sell") || key.includes("underperform")) {
      return {
        status: "danger",
        title: "Sell Rating",
        text: "Experts are warning that the stock is overpriced or facing challenges, suggesting investors should sell or avoid buying."
      }
    }
    return {
      status: "neutral",
      title: "No Consensus",
      text: "There are not enough professional analyst recommendations currently published for this stock to form a clear rating consensus."
    }
  }

  // --- RENDERING LANDING PAGE ---
  if (!hasStarted) {
    return (
      <div className="landing-container">
        <div className="landing-content">
          <div className="landing-brand">
            <span className="landing-logo-icon">🤖</span>
            <span className="landing-logo-text">FinBot</span>
          </div>
          
          <h1 className="landing-hero-title">Empower Your Stock Research with AI</h1>
          <p className="landing-hero-subtitle">
            Translate complex financial statements, technical indicators, and market news into simple, jargon-free insights designed for beginners.
          </p>

          <form onSubmit={handleLandingSearchSubmit} className="landing-search-form">
            <div className="landing-search-box">
              <Search className="landing-search-icon" size={20} />
              <input 
                type="text" 
                placeholder="Search by company name (e.g. Apple, Reliance) or ticker (e.g. AAPL)..."
                className="landing-search-input"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                disabled={isSearching}
              />
              <button type="submit" className="landing-search-btn" disabled={isSearching}>
                {isSearching ? "Searching..." : "Get Started"}
              </button>
            </div>
          </form>

          {/* Multi-match selection inside landing page */}
          {showMultiMatch && searchResults.length > 0 && (
            <div className="landing-multi-match">
              <div className="flex justify-between items-center mb-2 px-1">
                <span className="landing-multi-match-title-text">Select the correct matching company:</span>
                <X className="text-gray-400 cursor-pointer hover:text-white" size={16} onClick={() => setShowMultiMatch(false)} />
              </div>
              <div className="landing-match-grid">
                {searchResults.map((res, i) => (
                  <button 
                    key={i} 
                    className="landing-match-btn" 
                    onClick={() => handleLandingSelect(res.symbol, res.name)}
                  >
                    <div className="landing-match-btn-name">{res.name}</div>
                    <div className="landing-match-btn-meta">{res.symbol} • {res.exchange}</div>
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="trending-tags-section">
            <span className="trending-label font-semibold">Trending Searches:</span>
            <div className="trending-tags-list">
              <button onClick={() => handleLandingSelect('AAPL', 'Apple Inc.')} className="trending-tag">AAPL</button>
              <button onClick={() => handleLandingSelect('MSFT', 'Microsoft Corporation')} className="trending-tag">MSFT</button>
              <button onClick={() => handleLandingSelect('RELIANCE.NS', 'Reliance Industries Limited')} className="trending-tag">RELIANCE</button>
              <button onClick={() => handleLandingSelect('INFY.NS', 'Infosys Limited')} className="trending-tag">INFY</button>
            </div>
          </div>
        </div>
      </div>
    )
  }

  // --- RENDERING DASHBOARD VIEW ---
  return (
    <div className="app-container">
      {/* Sidebar Section */}
      <aside className="sidebar">
        <div className="brand cursor-pointer" onClick={() => { setHasStarted(false); setStockData(null); setSearchQuery(''); }}>
          <div className="brand-icon">🤖</div>
          <div className="brand-text">
            <h1>FinBot</h1>
            <p>AI Financial Research Assistant</p>
          </div>
        </div>

        {/* Sidebar Search Input */}
        <form onSubmit={handleSidebarSearchSubmit} className="search-section">
          <div className="search-box">
            <Search className="search-icon" size={18} />
            <input 
              type="text" 
              placeholder="Search ticker..."
              className="search-input"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              disabled={isSearching}
            />
          </div>
          {isSearching && <span className="text-xs text-blue-400">Searching matching database...</span>}
        </form>

        {/* Multi match selection dropdown in sidebar */}
        {showMultiMatch && (
          <div className="multi-match-container">
            <div className="flex justify-between items-center">
              <span className="multi-match-title">Multiple Matches:</span>
              <X className="text-gray-400 cursor-pointer hover:text-white" size={16} onClick={() => setShowMultiMatch(false)} />
            </div>
            <div className="match-options-list">
              {searchResults.map((res, i) => (
                <button 
                  key={i} 
                  className="match-option-btn" 
                  onClick={() => handleSelectTicker(res.symbol, res.name)}
                >
                  <span className="match-option-btn-name">{res.name} ({res.symbol})</span>
                  <span className="match-option-btn-meta">{res.exchange}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Selected Ticker info & stats */}
        {stockData && !stockData.error && (
          <div className="sidebar-section">
            <span className="sidebar-heading">Active Company Profile</span>
            <div className="company-card">
              <h2 className="company-name">{companyName}</h2>
              <span className="company-ticker">{selectedTicker}</span>
              
              <div className="meta-info-item">
                <span className="meta-label">Sector:</span>
                <span className="meta-value">{stockData.profile.sector}</span>
              </div>
              <div className="meta-info-item">
                <span className="meta-label">Industry:</span>
                <span className="meta-value">{stockData.profile.industry}</span>
              </div>
              <div className="meta-info-item">
                <span className="meta-label">Currency:</span>
                <span className="meta-value">{stockData.profile.currency}</span>
              </div>
              <div className="meta-info-item">
                <span className="meta-label">Website:</span>
                <a href={stockData.profile.website} target="_blank" rel="noreferrer" className="meta-value meta-link">
                  Visit site
                </a>
              </div>
            </div>

            <div className="sidebar-metric">
              <span className="sidebar-metric-label">Market Cap</span>
              <div className="sidebar-metric-value text-blue-400">
                {formatCurrency(stockData.profile.market_cap, stockData.profile.currency)}
              </div>
            </div>

            <div className="sidebar-metric">
              <span className="sidebar-metric-label">P/E Ratio</span>
              <div className="sidebar-metric-value text-emerald-400">
                {stockData.profile.pe_ratio ? stockData.profile.pe_ratio.toFixed(2) : 'N/A'}
              </div>
            </div>

            {stockData.technicals.current_price && (
              <div className="sidebar-metric">
                <span className="sidebar-metric-label">Current Share Price</span>
                <div className="sidebar-metric-value text-white">
                  {formatCurrency(stockData.technicals.current_price, stockData.profile.currency)}
                </div>
              </div>
            )}
          </div>
        )}
      </aside>

      {/* Main Panel Section */}
      <main className="main-content">
        {isLoadingStock ? (
          <div className="spinner-container">
            <div className="spinner"></div>
            <span className="text-gray-400 text-sm">Executing pipeline for {selectedTicker}...</span>
          </div>
        ) : stockData && stockData.error ? (
          <div className="card-glass border-red-500/20 text-center py-12 flex flex-col gap-4 items-center">
            <ShieldAlert className="text-red-500" size={48} />
            <h3 className="text-xl font-bold text-red-400">Error Fetching Pipeline Data</h3>
            <p className="text-gray-400 max-w-md">{stockData.error}</p>
            <button 
              onClick={() => { setHasStarted(false); setStockData(null); setSearchQuery(''); }}
              className="mt-2 text-sm text-blue-400 font-bold hover:underline"
            >
              ← Back to Homepage
            </button>
          </div>
        ) : stockData ? (
          <>
            {/* Tab Navigation header */}
            <div className="tabs-header">
              <button 
                className={`tab-btn ${activeTab === 'profile' ? 'active' : ''}`}
                onClick={() => setActiveTab('profile')}
              >
                <Building2 size={16} /> About Company
              </button>
              <button 
                className={`tab-btn ${activeTab === 'health' ? 'active' : ''}`}
                onClick={() => setActiveTab('health')}
              >
                <Activity size={16} /> Stock Health Report
              </button>
              <button 
                className={`tab-btn ${activeTab === 'news' ? 'active' : ''}`}
                onClick={() => setActiveTab('news')}
              >
                <Newspaper size={16} /> Recent News
              </button>
              <button 
                className={`tab-btn ${activeTab === 'chat' ? 'active' : ''}`}
                onClick={() => setActiveTab('chat')}
              >
                <MessageSquare size={16} /> AI Chatbot
              </button>
            </div>

            {/* Tab Views */}
            <div className="card-glass">
              {activeTab === 'profile' && (
                <div className="tab-panel">
                  <h3 className="text-2xl font-bold font-headings mb-2">About Company</h3>
                  <div className="layman-description text-gray-300">
                    {/* Render simplified summaries with inline markdown formatting */}
                    {stockData.profile.simplified_summary.split('\n').map((line, i) => {
                      if (!line.trim()) return null;
                      return <React.Fragment key={i}>{renderFormattedLine(line)}</React.Fragment>
                    })}
                  </div>
                  
                  <div className="border-t border-white/5 my-6 pt-6">
                    <h3 className="text-xl font-bold font-headings mb-4">Price Trend (1-Year)</h3>
                    <SVGAreaChart data={chartHistory} currency={stockData.profile.currency} />
                  </div>
                </div>
              )}

              {activeTab === 'health' && (
                <div className="tab-panel">
                  <h3 className="text-2xl font-bold font-headings mb-2">📋 Stock Health Report Card</h3>
                  <p className="text-sm text-gray-400 mb-4 font-medium">Complex financial metrics translated into simple, plain English checks.</p>

                  <h4 className="report-section-title text-blue-400">
                    <Activity size={18} /> Part 1: Price & Technical Momentum Checks
                  </h4>
                  <div className="report-card-grid">
                    <QACard question="1. Is the stock price rising or falling?" statusData={getQ1Signal()} />
                    <QACard question="2. Is the stock cheap ('On Sale') or expensive?" statusData={getQ2Signal()} />
                    <QACard question="3. Is the company performing above its long-term average?" statusData={getQ3Signal()} />
                    <QACard question="4. What is the tone of recent news?" statusData={getQ4Signal()} />
                  </div>

                  <h4 className="report-section-title text-emerald-400">
                    <Globe size={18} /> Part 2: Fundamental Business Health Checks
                  </h4>
                  <div className="report-card-grid">
                    <QACard question="5. Is the company stable and safe from debt?" statusData={getQ5Signal()} />
                    <QACard question="6. Is the business growing and making more money?" statusData={getQ6Signal()} />
                    <QACard question="7. Are the company's own leaders buying the stock?" statusData={getQ7Signal()} />
                    <QACard question="8. What do professional stock analysts recommend?" statusData={getQ8Signal()} />
                  </div>

                  {/* Advanced technical values toggle */}
                  <div className="border-t border-white/5 mt-8 pt-6">
                    <button 
                      onClick={() => setShowAdvancedProof(!showAdvancedProof)}
                      className="flex items-center gap-2 text-sm text-blue-400 font-semibold cursor-pointer hover:text-blue-300 transition-colors"
                    >
                      {showAdvancedProof ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                      Show Technical Proof (Advanced Indicators for Verification)
                    </button>
                    
                    {showAdvancedProof && (
                      <div className="grid grid-columns-1 md:grid-cols-2 gap-4 mt-4 bg-white/[0.02] border border-white/5 rounded-xl p-4 text-xs text-gray-400">
                        <div>
                          <p className="mb-2"><strong>Relative Strength Index (RSI 14):</strong> {stockData.technicals.rsi} (Values below 30 are cheap, above 70 are expensive)</p>
                          <p><strong>Short-Term Moving Average (SMA 50):</strong> {formatCurrency(stockData.technicals.sma50, stockData.profile.currency)}</p>
                        </div>
                        <div>
                          <p className="mb-2"><strong>MACD Momentum Crossover:</strong> {stockData.technicals.macd} / {stockData.technicals.macd_signal}</p>
                          <p><strong>Long-Term Moving Average (SMA 200):</strong> {formatCurrency(stockData.technicals.sma200, stockData.profile.currency)}</p>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {activeTab === 'news' && (
                <div className="tab-panel">
                  <h3 className="text-2xl font-bold font-headings mb-2">Latest News Articles</h3>
                  {stockData.news.length === 0 ? (
                    <div className="text-center py-12 text-gray-500 font-medium">No recent news articles found for this stock.</div>
                  ) : (
                    <div className="news-list">
                      {stockData.news.map((art, idx) => (
                        <div key={idx} className="news-card">
                          <div className="news-header">
                            <span className="news-source">{art.source}</span>
                            <span>•</span>
                            <span>{art.pub_date}</span>
                          </div>
                          <a 
                            href={art.url || "#"} 
                            target="_blank" 
                            rel="noreferrer" 
                            className="news-title"
                          >
                            {art.headline}
                          </a>
                          <p className="news-summary">{art.summary}</p>
                          {art.relevance_explanation && (
                            <div className="news-relevance-box">
                              <strong>💡 Why this matters to shareholders:</strong> {art.relevance_explanation}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'chat' && (
                <div className="tab-panel">
                  <h3 className="text-2xl font-bold font-headings mb-2">Chat with AI Stock Analyst</h3>
                  <p className="text-sm text-gray-400 mb-4 font-medium">Ask questions about this stock's financials, technical parameters, or recent news.</p>

                  <div className="chat-panel">
                    <div className="chat-history">
                      {chatHistory.length === 0 && (
                        <div className="text-center my-auto text-gray-500 text-sm flex flex-col items-center gap-2 font-medium">
                          <MessageSquare size={32} className="text-blue-500/40" />
                          <span>Start a conversation by typing below or clicking one of the suggested prompts.</span>
                        </div>
                      )}
                      
                      {chatHistory.map((msg, i) => (
                        <div key={i} className={`chat-message-row ${msg.role}`}>
                          <div className="chat-bubble">
                            {msg.content.split('\n').map((line, idx) => (
                              <React.Fragment key={idx}>
                                {renderFormattedLine(line)}
                              </React.Fragment>
                            ))}
                          </div>
                        </div>
                      ))}
                      
                      {isSendingChat && (
                        <div className="chat-message-row assistant">
                          <div className="chat-bubble flex gap-2 items-center text-gray-400 italic">
                            <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce"></div>
                            <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce [animation-delay:0.2s]"></div>
                            <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce [animation-delay:0.4s]"></div>
                          </div>
                        </div>
                      )}
                      <div ref={chatBottomRef} />
                    </div>

                    {/* Chat Starter prompts */}
                    {chatHistory.length === 0 && stockData.starter_questions && (
                      <div className="chat-suggestions">
                        <span className="suggestions-title">Suggested Starter Questions:</span>
                        {stockData.starter_questions.map((quest, i) => (
                          <button 
                            key={i} 
                            className="suggestion-pill"
                            onClick={() => handleSendMessage(quest)}
                          >
                            👉 {quest}
                          </button>
                        ))}
                      </div>
                    )}

                    {/* Chat input box */}
                    <div className="chat-input-area">
                      <input 
                        type="text" 
                        placeholder={`Ask about ${companyName} (${selectedTicker})...`}
                        className="chat-input-box"
                        value={chatInput}
                        onChange={(e) => setChatInput(e.target.value)}
                        onKeyDown={(e) => { if (e.key === 'Enter') handleSendMessage() }}
                        disabled={isSendingChat}
                      />
                      <button 
                        className="chat-send-btn" 
                        onClick={() => handleSendMessage()}
                        disabled={isSendingChat || !chatInput.trim()}
                      >
                        <Send size={16} />
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </>
        ) : null}
      </main>
    </div>
  )
}
