# Design Document: AI-Powered Strategy Builder System

## Overview

The AI-Powered Strategy Builder is a new, modular system that enables users to visually construct trading strategies using drag-and-drop blocks, refine them through conversational AI assistance, and validate them through backtesting. The system is built from scratch with no modifications to existing code, leveraging `bt` for strategy execution and backtesting, and `polars` for efficient data handling. The architecture emphasizes modularity, allowing new strategy blocks and tools to be added without touching core logic.

## Architecture

```mermaid
graph TB
    subgraph Client["Client Layer"]
        UI["Strategy Builder UI<br/>(React Components)"]
        Chat["AI Chat Sidebar<br/>(Conversational Interface)"]
    end
    
    subgraph API["API Layer"]
        StrategyRoute["Strategy Routes<br/>(CRUD Operations)"]
        ChatRoute["Chat Route<br/>(AI Assistance)"]
        BacktestRoute["Backtest Routes<br/>(Execution & Results)"]
    end
    
    subgraph Service["Service Layer"]
        SmartStrategyService["SmartStrategyService<br/>(Orchestration)"]
        AIAssistant["AI Assistant Service<br/>(LLM Integration)"]
        BlockRegistry["Block Registry<br/>(Block Management)"]
    end
    
    subgraph Core["Core Engine"]
        StrategyCompiler["Strategy Compiler<br/>(Block → bt Code)"]
        BacktestEngine["Backtest Engine<br/>(bt Wrapper)"]
        DataManager["Data Manager<br/>(Polars Integration)"]
    end
    
    subgraph Storage["Persistence Layer"]
        StrategyDB["Strategy Storage<br/>(Definitions & Metadata)"]
        ResultsDB["Results Storage<br/>(Backtest Results & Stats)"]
    end
    
    UI -->|Build/Edit| StrategyRoute
    Chat -->|Request Assistance| ChatRoute
    StrategyRoute -->|Orchestrate| SmartStrategyService
    ChatRoute -->|Process| AIAssistant
    SmartStrategyService -->|Query| BlockRegistry
    SmartStrategyService -->|Compile| StrategyCompiler
    AIAssistant -->|Suggest Blocks| BlockRegistry
    StrategyCompiler -->|Execute| BacktestEngine
    BacktestEngine -->|Load Data| DataManager
    DataManager -->|Query| StrategyDB
    SmartStrategyService -->|Persist| StrategyDB
    BacktestEngine -->|Store Results| ResultsDB
    UI -->|View Results| BacktestRoute
```

## Components and Interfaces

### 1. Strategy Builder UI (Client Layer)

**Purpose**: Provides a drag-and-drop interface for constructing strategies visually, similar to Zapier/n8n.

**Key Components**:
- `StrategyCanvas`: Main drag-and-drop workspace
- `BlockPalette`: Available blocks organized by category (Entry, Exit, Risk Management, Filters)
- `BlockNode`: Individual draggable block with configurable parameters
- `ConnectionLine`: Visual connections between blocks showing data flow
- `PropertiesPanel`: Edit block parameters and strategy metadata
- `StrategyPreview`: Real-time visualization of strategy structure

**Interface**:
```typescript
interface StrategyBuilderUI {
  renderCanvas(strategy: StrategyDefinition): void
  addBlock(blockType: string, position: Position): void
  connectBlocks(sourceId: string, targetId: string, port: string): void
  updateBlockConfig(blockId: string, config: BlockConfig): void
  saveStrategy(strategy: StrategyDefinition): Promise<void>
  loadStrategy(strategyId: string): Promise<StrategyDefinition>
}
```

### 2. AI Chat Sidebar (Client Layer)

**Purpose**: Conversational interface for AI-assisted strategy building and optimization.

**Key Components**:
- `ChatWindow`: Message display and input
- `SuggestionPanel`: AI-generated block suggestions
- `StrategyAnalyzer`: Real-time feedback on strategy structure
- `PromptTemplates`: Quick-start prompts for common strategies

**Interface**:
```typescript
interface AIChatSidebar {
  sendMessage(message: string): Promise<AIResponse>
  suggestBlocks(context: StrategyContext): Promise<BlockSuggestion[]>
  analyzeStrategy(strategy: StrategyDefinition): Promise<StrategyFeedback>
  applyAISuggestion(suggestion: BlockSuggestion): void
}
```

### 3. SmartStrategyService (Service Layer)

**Purpose**: Central orchestration service managing strategy lifecycle, compilation, and execution.

**Responsibilities**:
- Validate strategy structure and block configurations
- Compile visual strategy to executable bt code
- Manage strategy persistence and versioning
- Coordinate backtest execution
- Track strategy statistics and performance

**Interface**:
```typescript
interface SmartStrategyService {
  createStrategy(name: string, description: string): Promise<Strategy>
  updateStrategy(strategyId: string, definition: StrategyDefinition): Promise<Strategy>
  deleteStrategy(strategyId: string): Promise<void>
  getStrategy(strategyId: string): Promise<Strategy>
  listStrategies(filters?: StrategyFilters): Promise<Strategy[]>
  validateStrategy(definition: StrategyDefinition): Promise<ValidationResult>
  compileStrategy(definition: StrategyDefinition): Promise<CompiledStrategy>
  getStrategyStats(strategyId: string): Promise<StrategyStats>
}
```

### 4. AI Assistant Service (Service Layer)

**Purpose**: Handles LLM integration for conversational strategy building and optimization suggestions.

**Responsibilities**:
- Process user messages and generate contextual responses
- Suggest strategy blocks based on user intent
- Analyze strategy structure and provide optimization recommendations
- Generate natural language explanations of strategies

**Interface**:
```typescript
interface AIAssistantService {
  processUserMessage(message: string, context: StrategyContext): Promise<AIResponse>
  suggestBlocks(userIntent: string, currentStrategy: StrategyDefinition): Promise<BlockSuggestion[]>
  optimizeStrategy(strategy: StrategyDefinition): Promise<OptimizationSuggestion[]>
  explainStrategy(strategy: StrategyDefinition): Promise<string>
  validateStrategyLogic(strategy: StrategyDefinition): Promise<LogicValidation>
}
```

### 5. Block Registry (Service Layer)

**Purpose**: Manages available strategy blocks and their metadata, enabling extensibility.

**Responsibilities**:
- Register and retrieve block definitions
- Validate block configurations
- Provide block metadata for UI rendering
- Support dynamic block addition without core changes

**Interface**:
```typescript
interface BlockRegistry {
  registerBlock(block: BlockDefinition): void
  getBlock(blockId: string): BlockDefinition
  listBlocks(category?: string): BlockDefinition[]
  validateBlockConfig(blockId: string, config: BlockConfig): ValidationResult
  getBlockCategories(): string[]
  getBlockSchema(blockId: string): JSONSchema
}
```

### 6. Strategy Compiler (Core Engine)

**Purpose**: Translates visual strategy definitions into executable bt code.

**Responsibilities**:
- Parse strategy structure and block connections
- Generate bt-compatible Python code
- Handle data flow between blocks
- Inject entry/exit signals and risk management rules

**Interface**:
```typescript
interface StrategyCompiler {
  compile(strategy: StrategyDefinition): Promise<CompiledStrategy>
  validate(strategy: StrategyDefinition): Promise<CompilationError[]>
  generateCode(strategy: StrategyDefinition): Promise<string>
  optimizeCode(code: string): Promise<string>
}
```

### 7. Backtest Engine (Core Engine)

**Purpose**: Executes strategies against historical data using bt library.

**Responsibilities**:
- Load and prepare historical data via Polars
- Execute compiled strategies
- Collect performance metrics and statistics
- Handle multiple backtest runs with different parameters

**Interface**:
```typescript
interface BacktestEngine {
  runBacktest(strategy: CompiledStrategy, params: BacktestParams): Promise<BacktestResult>
  runMultipleBacktests(strategy: CompiledStrategy, paramSets: BacktestParams[]): Promise<BacktestResult[]>
  getBacktestResult(resultId: string): Promise<BacktestResult>
  listBacktestResults(strategyId: string): Promise<BacktestResult[]>
  cancelBacktest(resultId: string): Promise<void>
}
```

### 8. Data Manager (Core Engine)

**Purpose**: Handles data loading, preparation, and management using Polars.

**Responsibilities**:
- Load historical price data from various sources
- Prepare data for backtesting (alignment, missing values)
- Cache frequently used datasets
- Provide efficient data slicing for strategy execution

**Interface**:
```typescript
interface DataManager {
  loadData(symbol: string, startDate: Date, endDate: Date): Promise<DataFrame>
  prepareData(data: DataFrame, strategy: StrategyDefinition): Promise<DataFrame>
  getDataStats(data: DataFrame): DataStatistics
  cacheData(key: string, data: DataFrame): void
  getCachedData(key: string): DataFrame | null
}
```

## Data Models

### Strategy Definition

```typescript
interface StrategyDefinition {
  id: string
  name: string
  description: string
  version: number
  blocks: StrategyBlock[]
  connections: BlockConnection[]
  metadata: StrategyMetadata
  createdAt: Date
  updatedAt: Date
}

interface StrategyBlock {
  id: string
  type: string // e.g., "entry_signal", "exit_signal", "risk_management"
  category: string // e.g., "entry", "exit", "filter", "risk"
  config: BlockConfig
  position: Position // For UI rendering
  inputs: BlockInput[]
  outputs: BlockOutput[]
}

interface BlockConnection {
  id: string
  sourceBlockId: string
  targetBlockId: string
  sourcePort: string
  targetPort: string
  dataType: string
}

interface BlockConfig {
  [key: string]: any // Block-specific configuration
}

interface Position {
  x: number
  y: number
}

interface BlockInput {
  id: string
  name: string
  type: string // "signal", "number", "string", "dataframe"
  required: boolean
}

interface BlockOutput {
  id: string
  name: string
  type: string
}

interface StrategyMetadata {
  author: string
  tags: string[]
  isPublic: boolean
  backtestCount: number
  lastBacktestDate?: Date
  averageReturn?: number
  maxDrawdown?: number
}
```

### Block Definition

```typescript
interface BlockDefinition {
  id: string
  name: string
  category: string
  description: string
  icon: string
  inputs: BlockInputSchema[]
  outputs: BlockOutputSchema[]
  configSchema: JSONSchema
  implementation: BlockImplementation
  examples: BlockExample[]
}

interface BlockInputSchema {
  id: string
  name: string
  type: string
  required: boolean
  description: string
}

interface BlockOutputSchema {
  id: string
  name: string
  type: string
  description: string
}

interface BlockImplementation {
  language: "python" | "typescript"
  code: string
  dependencies: string[]
}

interface BlockExample {
  name: string
  description: string
  config: BlockConfig
  expectedOutput: any
}
```

### Compiled Strategy

```typescript
interface CompiledStrategy {
  id: string
  strategyId: string
  code: string
  entrySignals: SignalDefinition[]
  exitSignals: SignalDefinition[]
  riskRules: RiskRule[]
  dataRequirements: DataRequirement[]
  compiledAt: Date
}

interface SignalDefinition {
  name: string
  condition: string
  blockIds: string[]
}

interface RiskRule {
  type: "stop_loss" | "take_profit" | "position_size" | "max_drawdown"
  value: number
  blockIds: string[]
}

interface DataRequirement {
  symbol: string
  timeframe: string
  indicators: string[]
}
```

### Backtest Result

```typescript
interface BacktestResult {
  id: string
  strategyId: string
  strategyVersion: number
  params: BacktestParams
  status: "pending" | "running" | "completed" | "failed"
  metrics: BacktestMetrics
  trades: Trade[]
  equity: EquityCurve
  drawdown: DrawdownData
  startedAt: Date
  completedAt?: Date
  error?: string
}

interface BacktestParams {
  symbol: string
  startDate: Date
  endDate: Date
  initialCapital: number
  commissionPercentage: number
  slippagePercentage: number
  timeframe: string
}

interface BacktestMetrics {
  totalReturn: number
  annualizedReturn: number
  sharpeRatio: number
  maxDrawdown: number
  winRate: number
  profitFactor: number
  totalTrades: number
  winningTrades: number
  losingTrades: number
  averageWin: number
  averageLoss: number
  bestTrade: number
  worstTrade: number
}

interface Trade {
  entryDate: Date
  exitDate: Date
  entryPrice: number
  exitPrice: number
  quantity: number
  pnl: number
  pnlPercentage: number
  duration: number
}

interface EquityCurve {
  dates: Date[]
  values: number[]
}

interface DrawdownData {
  dates: Date[]
  values: number[]
  maxDrawdownDate: Date
  maxDrawdownValue: number
}
```

### Strategy Statistics

```typescript
interface StrategyStats {
  strategyId: string
  totalBacktests: number
  averageReturn: number
  bestReturn: number
  worstReturn: number
  averageSharpeRatio: number
  averageMaxDrawdown: number
  lastBacktestDate: Date
  createdDate: Date
  modifiedDate: Date
  blockCount: number
  connectionCount: number
}
```

## API Endpoints Structure

### Strategy Management Routes

```
POST   /api/strategies                    # Create new strategy
GET    /api/strategies                    # List all strategies
GET    /api/strategies/:id                # Get strategy details
PUT    /api/strategies/:id                # Update strategy
DELETE /api/strategies/:id                # Delete strategy
POST   /api/strategies/:id/validate       # Validate strategy
POST   /api/strategies/:id/compile        # Compile strategy
GET    /api/strategies/:id/stats          # Get strategy statistics
```

### Chat Route

```
POST   /api/chat                          # Send message to AI assistant
GET    /api/chat/history/:strategyId      # Get chat history for strategy
POST   /api/chat/suggest-blocks           # Get block suggestions
POST   /api/chat/analyze-strategy         # Analyze strategy with AI
```

### Backtest Routes

```
POST   /api/backtests                     # Start new backtest
GET    /api/backtests/:id                 # Get backtest result
GET    /api/backtests                     # List backtest results
DELETE /api/backtests/:id                 # Delete backtest result
POST   /api/backtests/:id/cancel          # Cancel running backtest
GET    /api/strategies/:id/backtests      # List backtests for strategy
```

### Block Registry Routes

```
GET    /api/blocks                        # List all available blocks
GET    /api/blocks/:id                    # Get block definition
GET    /api/blocks/categories             # List block categories
GET    /api/blocks/:id/schema             # Get block configuration schema
```

## UI Component Hierarchy

```
App
├── StrategyBuilder (Main Layout)
│   ├── Header
│   │   ├── StrategyTitle
│   │   ├── SaveButton
│   │   └── VersionControl
│   ├── MainContent
│   │   ├── StrategyCanvas
│   │   │   ├── BlockPalette (Left Sidebar)
│   │   │   │   ├── CategoryTabs
│   │   │   │   └── BlockList
│   │   │   ├── Canvas (Center)
│   │   │   │   ├── BlockNode (Multiple)
│   │   │   │   │   ├── BlockHeader
│   │   │   │   │   ├── BlockInputs
│   │   │   │   │   ├── BlockOutputs
│   │   │   │   │   └── BlockConfig
│   │   │   │   └── ConnectionLine (Multiple)
│   │   │   └── PropertiesPanel (Right Sidebar)
│   │   │       ├── BlockProperties
│   │   │       ├── StrategyMetadata
│   │   │       └── ValidationStatus
│   │   └── AIChatSidebar (Right Panel)
│   │       ├── ChatWindow
│   │       ├── MessageList
│   │       ├── InputBox
│   │       ├── SuggestionPanel
│   │       └── StrategyAnalyzer
│   └── Footer
│       ├── BacktestButton
│       ├── StatusIndicator
│       └── PerformanceMetrics
└── BacktestResults (Modal/Page)
    ├── MetricsOverview
    ├── EquityCurve
    ├── DrawdownChart
    ├── TradeList
    └── ComparisonTools
```

## Integration Points with bt Library

### Strategy Execution Flow

```
StrategyDefinition
    ↓
StrategyCompiler (generates Python code)
    ↓
CompiledStrategy (bt-compatible code)
    ↓
BacktestEngine (executes via bt)
    ↓
bt.Backtest (runs strategy)
    ↓
BacktestResult (collects metrics)
```

### bt Integration Details

```typescript
interface BTIntegration {
  // Compile strategy to bt.Strategy subclass
  generateBTStrategy(strategy: StrategyDefinition): string
  
  // Execute backtest using bt
  executeBT(btCode: string, data: DataFrame, params: BacktestParams): Promise<BacktestResult>
  
  // Extract metrics from bt results
  extractMetrics(btResults: any): BacktestMetrics
  
  // Handle signal generation from blocks
  generateSignalCode(blocks: StrategyBlock[]): string
}
```

### Polars Data Integration

```typescript
interface PolarsIntegration {
  // Load data into Polars DataFrame
  loadHistoricalData(symbol: string, dates: DateRange): Promise<DataFrame>
  
  // Prepare data for bt (alignment, indicators)
  prepareForBacktest(data: DataFrame, indicators: string[]): Promise<DataFrame>
  
  // Efficient data slicing for strategy execution
  sliceData(data: DataFrame, startDate: Date, endDate: Date): DataFrame
  
  // Calculate statistics
  calculateStats(data: DataFrame): DataStatistics
}
```

## Extensibility: Adding New Blocks

### Process for Adding a New Block

1. **Define Block Schema**:
   ```typescript
   const newBlock: BlockDefinition = {
     id: "custom_entry_signal",
     name: "Custom Entry Signal",
     category: "entry",
     inputs: [...],
     outputs: [...],
     configSchema: {...}
   }
   ```

2. **Implement Block Logic**:
   ```typescript
   const implementation: BlockImplementation = {
     language: "python",
     code: `
       def custom_entry_signal(data, param1, param2):
         # Block logic here
         return signal
     `,
     dependencies: ["numpy", "pandas"]
   }
   ```

3. **Register Block**:
   ```typescript
   blockRegistry.registerBlock({...newBlock, implementation})
   ```

4. **No Core Changes Required**: The block is immediately available in the UI and can be used in strategies.

## Error Handling

### Strategy Validation Errors

- Invalid block configurations
- Missing required inputs
- Circular connections
- Incompatible data types between blocks

### Compilation Errors

- Syntax errors in generated code
- Missing dependencies
- Invalid signal definitions

### Backtest Errors

- Insufficient data
- Invalid parameters
- Runtime errors during execution
- Memory constraints

### Recovery Strategies

- Provide detailed error messages with suggestions
- Validate at multiple stages (UI, compilation, execution)
- Implement graceful degradation
- Log errors for debugging

## Performance Considerations

- **Lazy Compilation**: Only compile when backtest is initiated
- **Data Caching**: Cache frequently used historical data
- **Parallel Backtests**: Support multiple backtest runs simultaneously
- **Incremental Validation**: Validate blocks as they're added
- **Efficient Data Structures**: Use Polars for fast data operations

## Security Considerations

- **Code Injection Prevention**: Sanitize block code before execution
- **Sandboxed Execution**: Run backtests in isolated environments
- **Access Control**: Implement strategy ownership and sharing permissions
- **Data Privacy**: Encrypt sensitive strategy definitions
- **Audit Logging**: Track all strategy modifications and backtest executions

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Strategy Creation Persistence

*For any* strategy created with valid metadata, retrieving that strategy by ID should return the same metadata and structure.

**Validates: Requirements 1.1, 1.2, 19.1**

### Property 2: Strategy Update Idempotence

*For any* strategy, updating it with the same definition multiple times should result in the same final state.

**Validates: Requirements 1.3, 19.2**

### Property 3: Block Registration and Retrieval

*For any* block registered with the Block Registry, retrieving it by ID should return the exact block definition that was registered.

**Validates: Requirements 2.1, 2.2, 32.1**

### Property 4: Block Configuration Validation

*For any* block configuration, the validator should accept all configurations that conform to the block's JSON schema and reject all configurations that do not.

**Validates: Requirements 2.4, 37.1**

### Property 5: Strategy Compilation Produces Valid Code

*For any* valid strategy, compiling it should produce Python code that is syntactically valid and compatible with the bt library.

**Validates: Requirements 4.1, 4.2**

### Property 6: Compiled Strategy Execution

*For any* compiled strategy executed with valid backtest parameters, the backtest should complete and produce metrics with all required fields populated.

**Validates: Requirements 5.1, 5.2, 40.1**

### Property 7: Backtest Result Persistence Round Trip

*For any* backtest result, storing it and then retrieving it should produce an equivalent result with the same metrics, trades, and curves.

**Validates: Requirements 6.1, 20.1**

### Property 8: Data Loading and Caching

*For any* symbol and date range, loading data twice should return the same DataFrame both times, with the second load returning cached data.

**Validates: Requirements 7.1, 21.1, 21.2**

### Property 9: Data Preparation Alignment

*For any* multiple symbols, preparing data should align all DataFrames to the same dates with no mismatches.

**Validates: Requirements 7.3, 45.2**

### Property 10: Indicator Calculation Consistency

*For any* historical data and indicator specification, calculating the indicator multiple times should produce identical results.

**Validates: Requirements 44.1, 44.2**

### Property 11: Block Connection Type Compatibility

*For any* two blocks, connecting them should only succeed if the source block's output type matches the target block's input type.

**Validates: Requirements 34.1, 34.2**

### Property 12: Circular Connection Detection

*For any* strategy, if a circular connection would be created, the system should prevent it and report an error.

**Validates: Requirements 35.1, 35.2**

### Property 13: Required Input Validation

*For any* strategy with blocks that have required inputs, validation should fail if any required input is not connected or configured.

**Validates: Requirements 36.1, 36.2**

### Property 14: API Response Consistency

*For any* API request that succeeds, the response should contain the requested data in the documented format with all required fields.

**Validates: Requirements 18.1, 18.2**

### Property 15: Backtest Parameter Validation

*For any* invalid backtest parameters (negative capital, invalid dates, out-of-range percentages), the system should reject them with an appropriate error.

**Validates: Requirements 39.1, 39.2, 39.3**

### Property 16: Equity Curve Monotonicity

*For any* backtest result, the equity curve should start at the initial capital and end at the final capital value.

**Validates: Requirements 41.1, 41.2**

### Property 17: Drawdown Calculation Correctness

*For any* equity curve, the maximum drawdown should be the largest peak-to-trough decline, and the drawdown curve should never exceed the maximum drawdown.

**Validates: Requirements 42.1, 42.2**

### Property 18: Trade List Completeness

*For any* backtest result, the sum of all trade P&Ls plus commissions and slippage should approximately equal the total return.

**Validates: Requirements 43.1, 43.2**

### Property 19: Strategy Version Increment

*For any* strategy modification, the version number should increase by exactly one.

**Validates: Requirements 33.1**

### Property 20: Block Extensibility

*For any* newly registered block, it should be immediately available in the Block Registry without requiring system restart or core changes.

**Validates: Requirements 32.1, 32.2**

### Property 21: Code Injection Prevention

*For any* block code containing special characters or injection attempts, the system should sanitize it before execution.

**Validates: Requirements 22.1, 22.2**

### Property 22: Sandboxed Execution Resource Limits

*For any* backtest execution, if it exceeds memory or time limits, the system should terminate it and return an error.

**Validates: Requirements 23.2, 23.3, 23.4**

### Property 23: Error Message Informativeness

*For any* validation or compilation error, the error message should include the specific block ID or field that caused the error.

**Validates: Requirements 24.1, 24.2**

### Property 24: Concurrent Backtest Isolation

*For any* multiple concurrent backtests, each should maintain separate execution contexts and not interfere with each other.

**Validates: Requirements 28.2**

### Property 25: Position Sizing Constraint

*For any* position sizing calculation, the resulting position size should not exceed available capital.

**Validates: Requirements 47.2**

### Property 26: Stop Loss Execution

*For any* trade with a stop loss, if the price falls below the stop loss level, the trade should be exited at or below that level.

**Validates: Requirements 48.1, 48.2**

### Property 27: Take Profit Execution

*For any* trade with a take profit, if the price rises above the take profit level, the trade should be exited at or above that level.

**Validates: Requirements 49.1, 49.2**

### Property 28: Maximum Drawdown Enforcement

*For any* strategy with a maximum drawdown rule, if the drawdown exceeds the threshold, no new trades should be generated.

**Validates: Requirements 50.1, 50.2**

## Dependencies

- **bt**: Strategy execution and backtesting framework
- **polars**: High-performance data manipulation
- **React**: UI framework for strategy builder
- **LLM API**: For AI assistant (OpenAI, Anthropic, etc.)
- **Python**: Backend runtime for strategy compilation and execution
- **PostgreSQL/MongoDB**: Strategy and results persistence
