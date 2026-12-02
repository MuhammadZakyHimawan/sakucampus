export type TransactionType =
  | 'income'
  | 'expense'
  | 'transfer'
  | 'savings'
  | 'savings_withdrawal';
export type TransactionSource = 'manual' | 'telegram';

export type ExpenseCategory =
  | 'Kebutuhan Primer'
  | 'Gaya Hidup'
  | 'Pendidikan'
  | 'Transportasi'
  | 'Kesehatan'
  | 'Tagihan'
  | 'Lainnya';

export type IncomeCategory =
  | 'Uang Saku'
  | 'Beasiswa'
  | 'Gaji/Part-time'
  | 'Hadiah'
  | 'Lainnya';

export type TransactionCategory =
  | ExpenseCategory
  | IncomeCategory
  | (string & {});
export type BudgetStatus = 'safe' | 'warning' | 'exceeded';
export type NotificationType = 'budget' | 'balance' | 'goal' | 'info';
export type NotificationSeverity = 'normal' | 'warning' | 'critical';
export type FinancialStatus = 'normal' | 'warning' | 'critical';
export type PeriodPreset = '7d' | '30d' | 'month';
export type ReportPeriodPreset = '7d' | '30d' | 'month' | 'all';
export type TelegramMode = 'polling' | 'webhook' | 'disabled';

export interface User {
  id: string;
  name: string;
  email: string;
  currency: string;
  initialBalance: number;
  minBalance: number;
  avatarUrl?: string | null;
  isAdmin?: boolean;
}

export interface AuthSessionResponse {
  accessToken: string;
  tokenType: string;
  expiresIn: number;
  user: User;
}

export interface RegisterInput {
  name: string;
  email: string;
  password: string;
}

export interface ChangePasswordInput {
  currentPassword: string;
  newPassword: string;
}

export interface Transaction {
  id: string;
  description: string;
  amount: number;
  type: TransactionType;
  category: TransactionCategory;
  date: string;
  source: TransactionSource;
  note?: string | null;
  rawText?: string | null;
  nlpConfidence?: number | null;
}

export interface TransactionInput {
  description: string;
  amount: number;
  type: TransactionType;
  category: TransactionCategory;
  date: string;
  note?: string;
}

export interface Budget {
  id: string;
  category: ExpenseCategory;
  limit: number;
  periodStart: string;
  periodEnd: string;
}

export interface BudgetInput {
  category: ExpenseCategory;
  limit: number;
  periodStart: string;
  periodEnd: string;
}

export interface Goal {
  id: string;
  name: string;
  targetAmount: number;
  savedAmount: number;
  withdrawnAmount: number;
  isDisbursed: boolean;
  deadline: string;
}

export interface GoalInput {
  name: string;
  targetAmount: number;
  deadline: string;
}

export interface AppNotification {
  id: string;
  type: NotificationType;
  severity?: NotificationSeverity;
  ruleCode?: string | null;
  title: string;
  message: string;
  date: string;
  read: boolean;
  link?: string | null;
  sentToTelegram?: boolean;
}

export interface RuleAlert {
  ruleCode: string;
  notificationType: NotificationType;
  severity: NotificationSeverity;
  title: string;
  message: string;
  dedupKey: string;
  link: string;
}

export interface ExpenseCategoryItem {
  id: string | null;
  name: string;
  isDefault: boolean;
}

export interface EducationArticle {
  id: string;
  title: string;
  linkUrl: string;
  imageUrl?: string | null;
  tags: string[];
  isPublished: boolean;
  publishedAt?: string | null;
  createdAt: string;
}

export interface EducationArticleInput {
  title: string;
  linkUrl: string;
  imageUrl?: string | null;
  tags: string[];
  isPublished: boolean;
}

export type AiSource = 'gemini' | 'nlp_local';
export type AiOperation = 'gemini_test' | 'nlp_parse' | 'nlp_fallback';
export type AiStatus = 'success' | 'failure';
export type SecurityEvent = 'login_success' | 'login_failed' | 'logout';
export type SecurityStatus = 'success' | 'failure';

export interface AiUsageGroup {
  key: string;
  requests: number;
  successRate: number;
  tokens: number;
  estimatedCost: number;
}

export interface AiMonitoringSummary {
  totalRequests: number;
  successfulRequests: number;
  failedRequests: number;
  successRate: number;
  totalTokensIn: number;
  totalTokensOut: number;
  totalTokens: number;
  estimatedCost: number;
  bySource: AiUsageGroup[];
  byModel: AiUsageGroup[];
}

export interface AiUsageLog {
  id: string;
  createdAt: string;
  source: AiSource;
  operation: AiOperation;
  modelName: string;
  actorEmail?: string | null;
  success: boolean;
  tokensIn: number;
  tokensOut: number;
  estimatedCost: number;
  errorType?: string | null;
}

export interface AiMonitoringLogs {
  items: AiUsageLog[];
  total: number;
  limit: number;
  offset: number;
}

export interface GeminiTestResult {
  text: string;
  model: string;
  tokensIn: number;
  tokensOut: number;
  estimatedCost: number;
}

export interface SecurityLog {
  id: string;
  createdAt: string;
  event: SecurityEvent;
  status: SecurityStatus;
  actorEmail?: string | null;
  targetEmail?: string | null;
  ipAddress?: string | null;
  device?: string | null;
  failureReason?: string | null;
}

export interface SecuritySummary {
  totalEvents: number;
  successCount: number;
  failureCount: number;
  failedLoginCount: number;
}

export interface SecurityLogs {
  items: SecurityLog[];
  total: number;
  limit: number;
  offset: number;
}

export interface FinanceSettings {
  initialBalance: number;
  minBalance: number;
  currency: string;
  period: PeriodPreset;
  notifyBudget: boolean;
  notifyBalance: boolean;
  notifyGoal: boolean;
}

export interface FinancePreferences {
  period: PeriodPreset;
  notifyBudget: boolean;
  notifyBalance: boolean;
  notifyGoal: boolean;
}

export interface TelegramStatus {
  connected: boolean;
  username?: string;
  telegramUsername?: string | null;
  telegramUserId?: string | null;
  linkedAt?: string | null;
  botUsername?: string | null;
  botConfigured?: boolean;
  mode?: TelegramMode;
  simulated?: boolean;
}

export interface TelegramLinkTokenResponse {
  token: string;
  expiresAt: string;
  deepLink?: string | null;
  startCommand: string;
}

export interface PeriodRange {
  start: string;
  end: string;
  label: string;
}

export interface CategoryTotal {
  category: string;
  total: number;
}

export interface DashboardSummary {
  balance: number;
  minBalance: number;
  totalSavings: number;
  income: number;
  expense: number;
  net: number;
  burnRate: number;
  runwayDays?: number | null;
  safeDailySpend?: number;
  financialStatus?: FinancialStatus;
}

export interface CashflowPoint {
  key: string;
  label: string;
  rangeLabel: string;
  income: number;
  expense: number;
}

export interface BudgetOverviewItem {
  budget: Budget;
  used: number;
  remaining: number;
  percentage: number;
  status: BudgetStatus;
}

export type InsightTone = 'positive' | 'warning' | 'danger' | 'info';

export interface FinancialInsight {
  id: string;
  tone: InsightTone;
  title: string;
  description: string;
}

export interface DashboardData {
  period: PeriodPreset;
  range: PeriodRange;
  summary: DashboardSummary;
  cashflow: CashflowPoint[];
  categories: CategoryTotal[];
  budgets: BudgetOverviewItem[];
  goals?: Goal[];
  insights: FinancialInsight[];
  ruleAlerts?: RuleAlert[];
  recentTransactions: Transaction[];
  transactionCount: number;
}

export interface ReportSummary {
  income: number;
  expense: number;
  net: number;
  dailyAverageExpense: number;
  transactionCount: number;
}

export interface ReportComparison {
  previous: ReportSummary;
  incomeChange: number | null;
  expenseChange: number | null;
  netChange: number | null;
}

export interface ReportData {
  range: PeriodRange;
  previousRange: PeriodRange;
  balance?: number;
  minBalance?: number;
  dailyBurnRate?: number;
  runwayDays?: number | null;
  safeDailySpend?: number;
  financialStatus?: FinancialStatus;
  summary: ReportSummary;
  comparison: ReportComparison;
  cashflow: CashflowPoint[];
  categories: CategoryTotal[];
  budgets?: BudgetOverviewItem[];
  goals?: Goal[];
  ruleAlerts?: RuleAlert[];
  transactions: Transaction[];
}
