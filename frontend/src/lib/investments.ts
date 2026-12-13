export type RiskLevel = 'zero' | 'baixo'

export interface PassiveInstrument {
  id: string
  name: string
  currency: string
  issuer: string
  risk: RiskLevel
  riskLabel: string
  yieldBasis: string
  referenceYieldPct: number
  liquidity: string
  dailyAccrual: boolean
  minimum: string
  residency: string
  notes: string
}

export interface CurrencyInvestmentProfile {
  currency: string
  currencyName: string
  riskFreeRateName: string
  riskFreeReferencePct: number
  depositGuarantee: string
  summary: string
  instruments: PassiveInstrument[]
}

const BRL: CurrencyInvestmentProfile = {
  currency: 'BRL',
  currencyName: 'Real Brasileiro',
  riskFreeRateName: 'CDI / Selic',
  riskFreeReferencePct: 10.65,
  depositGuarantee: 'FGC cobre até R$ 250 mil por CPF/instituição',
  summary:
    'No Brasil existem várias opções de risco zero ou garantido que rendem atreladas ao CDI, ' +
    'com liquidez diária ou vencimento curto. É a moeda com o maior leque de renda passiva protegida.',
  instruments: [
    {
      id: 'tesouro-selic',
      name: 'Tesouro Selic (Tesouro Direto)',
      currency: 'BRL',
      issuer: 'Governo Federal',
      risk: 'zero',
      riskLabel: 'Risco zero (soberano)',
      yieldBasis: '100% do CDI',
      referenceYieldPct: 10.65,
      liquidity: 'Diária (resgate em dias úteis)',
      dailyAccrual: true,
      minimum: 'A partir de ~R$ 30',
      residency: 'Qualquer pessoa física com CPF',
      notes: 'Título público mais líquido do país; marcação a mercado, mas oscilação mínima.',
    },
    {
      id: 'cdb-cdi',
      name: 'CDB 100% do CDI',
      currency: 'BRL',
      issuer: 'Bancos (ex.: 102% CDI em bancos médios)',
      risk: 'zero',
      riskLabel: 'Risco zero (coberto pelo FGC + gestão sólida)',
      yieldBasis: '100% a 120% do CDI conforme o emissor',
      referenceYieldPct: 10.65,
      liquidity: 'Vencimento (1 a 36 meses); alguns com liquidez diária',
      dailyAccrual: true,
      minimum: 'A partir de R$ 1 em plataformas digitais',
      residency: 'Qualquer pessoa física com CPF',
      notes: 'Pague IMF cedo só se render mais que o FGC de um banco maior. IR regressivo (22,5% → 15%).',
    },
    {
      id: 'lca-lci',
      name: 'LCA / LCI (Letras de Crédito)',
      currency: 'BRL',
      issuer: 'Bancos',
      risk: 'zero',
      riskLabel: 'Risco zero (coberto pelo FGC)',
      yieldBasis: '~90% a 98% do CDI, isenta de IR',
      referenceYieldPct: 9.6,
      liquidity: 'Vencimento (carência mínima de 90 dias)',
      dailyAccrual: true,
      minimum: 'A partir de R$ 1.000',
      residency: 'Qualquer pessoa física com CPF',
      notes: 'Isenção de IR costuma compensar o rendimento menor para prazos curtos.',
    },
    {
      id: 'fundo-di',
      name: 'Fundo DI / Renda Fixa Simples',
      currency: 'BRL',
      issuer: 'Gestoras (ex.: fundos de bancos e asset managers)',
      risk: 'baixo',
      riskLabel: 'Baixo risco',
      yieldBasis: 'CDI líquido de taxa de administração',
      referenceYieldPct: 10.5,
      liquidity: 'D+0 ou D+1',
      dailyAccrual: true,
      minimum: 'A partir de R$ 100',
      residency: 'Qualquer investidor',
      notes: 'Praticidade de aplicar/resgatar todo dia; atente à taxa de administração e ao come-cotas semestral.',
    },
    {
      id: 'poupanca',
      name: 'Poupança',
      currency: 'BRL',
      issuer: 'Bancos',
      risk: 'zero',
      riskLabel: 'Risco zero',
      yieldBasis: 'TR + 0,5% ao mês (com Selic acima de 8,5%)',
      referenceYieldPct: 6.2,
      liquidity: 'Imediata (rendimento no aniversário mensal)',
      dailyAccrual: false,
      minimum: 'Qualquer valor',
      residency: 'Qualquer pessoa física com CPF',
      notes: 'Rende menos que o CDI e só credita no aniversário; use como reserva de emergência.',
    },
  ],
}

const USD: CurrencyInvestmentProfile = {
  currency: 'USD',
  currencyName: 'Dólar Americano',
  riskFreeRateName: 'Fed Funds / Treasury Bills',
  riskFreeReferencePct: 4.3,
  depositGuarantee: 'FDIC cobre até US$ 250 mil por depositante/banco',
  summary:
    'Para dólar existe risco zero com liquidez diária: contas de alto rendimento seguradas pelo FDIC ' +
    'e T-Bills do Tesouro americano com prazos de 4 a 52 semanas.',
  instruments: [
    {
      id: 'us-tbill',
      name: 'US Treasury Bills (T-Bills)',
      currency: 'USD',
      issuer: 'Tesouro dos EUA',
      risk: 'zero',
      riskLabel: 'Risco zero (soberano)',
      yieldBasis: 'Pré-fixado no leilão (4, 8, 13, 26 ou 52 semanas)',
      referenceYieldPct: 4.3,
      liquidity: 'No vencimento; revenda no secundário via corretora',
      dailyAccrual: false,
      minimum: 'US$ 100 (no leilão, para residentes)',
      residency: 'Treasury Direct é só para residentes; estrangeiros usam corretora/ETF de T-Bill',
      notes: 'ETF de T-Bills (ex.: SGOV, BIL) dá a mesma exposição com liquidez diária e sem mínimo alto.',
    },
    {
      id: 'hysa',
      name: 'Conta poupança de alto rendimento (HYSA)',
      currency: 'USD',
      issuer: 'Bancos com FDIC (ex.: Ally, Marcus, Discover)',
      risk: 'zero',
      riskLabel: 'Risco zero (segurado FDIC até US$ 250 mil)',
      yieldBasis: ' taxa APY divulgada diariamente',
      referenceYieldPct: 4.0,
      liquidity: 'D+0 (transferências imediatas)',
      dailyAccrual: true,
      minimum: 'US$ 0 a US$ 100 conforme o banco',
      residency: 'Requer endereço/contas nos EUA (nem todo banco aceita não-residentes)',
      notes: 'Rende juros diariamente e credita mensalmente; disponível em fintechs brasileiras com conta USD.',
    },
    {
      id: 'us-mmf',
      name: 'Money Market Fund (Fundo do mercado monetário)',
      currency: 'USD',
      issuer: 'Gestoras (ex.: Vanguard, Fidelity, BlackRock)',
      risk: 'baixo',
      riskLabel: 'Baixo risco (não é segurado, mas colateral em títulos públicos)',
      yieldBasis: 'Rendimento proporcional aos títulos de curtíssimo prazo na carteira',
      referenceYieldPct: 4.2,
      liquidity: 'D+0 ou D+1',
      dailyAccrual: true,
      minimum: 'US$ 1.000 ou 1 cota',
      residency: 'Acessível via corretoras internacionais',
      notes: 'MQY/SGOV e fundos como VMFXX são a forma mais simples de render em USD com liquidez diária.',
    },
    {
      id: 'us-cd',
      name: 'CD (Certificado de Depósito bancário)',
      currency: 'USD',
      issuer: 'Bancos americanos',
      risk: 'zero',
      riskLabel: 'Risco zero (segurado FDIC)',
      yieldBasis: ' taxa fixa definida na aplicação',
      referenceYieldPct: 4.1,
      liquidity: 'No vencimento ( resgate antecipado com multa)',
      dailyAccrual: false,
      minimum: 'US$ 500 a US$ 1.000',
      residency: 'Conta em banco dos EUA',
      notes: 'Prazos de 3 meses a 5 anos; quanto maior o prazo, maior a taxa.',
    },
  ],
}

const EUR: CurrencyInvestmentProfile = {
  currency: 'EUR',
  currencyName: 'Euro',
  riskFreeRateName: 'Taxa de depósito do BCE / Bunds',
  riskFreeReferencePct: 2.5,
  depositGuarantee: 'Fundo de garantia da UE cobre até € 100 mil por banco',
  summary:
    'Para euros há risco zero via depósitos a prazo cobertos pelo garantidor europeu e títulos públicos ' +
    'de curtíssimo prazo (Bunds alemães) negociados em corretoras.',
  instruments: [
    {
      id: 'de-bund',
      name: 'Bunds alemães / T-Bills europeus',
      currency: 'EUR',
      issuer: 'Governos da zona do euro (Alemanha, Países Baixos)',
      risk: 'zero',
      riskLabel: 'Risco zero (soberano)',
      yieldBasis: 'Pré-fixado no leilão secundário',
      referenceYieldPct: 2.4,
      liquidity: 'Vencimento ou venda no secundário',
      dailyAccrual: false,
      minimum: '€ 1.000 (via corretora)',
      residency: 'Acessível via corretoras europeias/internacionais',
      notes: ' ETF de dívida de curtíssimo prazo em EUR dá liquidez diária com a mesma base.',
    },
    {
      id: 'eur-deposito',
      name: 'Depósito a prazo em banco da zona do euro',
      currency: 'EUR',
      issuer: 'Bancos da UE',
      risk: 'zero',
      riskLabel: 'Risco zero (coberto pelo garantidor até € 100 mil)',
      yieldBasis: ' taxa fixa acordada na abertura',
      referenceYieldPct: 2.8,
      liquidity: 'No vencimento (1 a 24 meses)',
      dailyAccrual: false,
      minimum: '€ 1.000',
      residency: 'Conta em banco europeu',
      notes: 'Melhores taxas em bancos digitais; rendimento simples, pago no vencimento.',
    },
    {
      id: 'eur-mmf',
      name: 'Money Market Fund / ETF monetário em EUR',
      currency: 'EUR',
      issuer: 'Gestoras europeias',
      risk: 'baixo',
      riskLabel: 'Baixo risco',
      yieldBasis: ' taxa do mercado monetário de curtíssimo prazo',
      referenceYieldPct: 2.6,
      liquidity: 'D+0 ou D+1',
      dailyAccrual: true,
      minimum: '1 cota do ETF',
      residency: 'Acessível via corretoras europeias',
      notes: ' ETFs como XEON (dívida pública de 1 dia) renderiam próximo à taxa do BCE.',
    },
  ],
}

const GBP: CurrencyInvestmentProfile = {
  currency: 'GBP',
  currencyName: 'Libra Esterlina',
  riskFreeRateName: 'Bank Rate / Gilts',
  riskFreeReferencePct: 4.0,
  depositGuarantee: 'FSCS cobre até £ 85 mil por banco',
  summary:
    'Para libras há risco zero em Gilts curtos do Reino Unido e contas poupança reguladas pelo FSCS.',
  instruments: [
    {
      id: 'uk-gilt',
      name: 'Gilts / T-Bills do Reino Unido',
      currency: 'GBP',
      issuer: 'UK Debt Management Office',
      risk: 'zero',
      riskLabel: 'Risco zero (soberano)',
      yieldBasis: 'Pré-fixado no leilão',
      referenceYieldPct: 4.0,
      liquidity: 'Vencimento ou secundário',
      dailyAccrual: false,
      minimum: '£ 500 (via corretora)',
      residency: 'Corretoras com acesso ao mercado britânico',
      notes: 'T-Bills britânicos têm prazos curtos e liquidez diária via mercado secundário.',
    },
    {
      id: 'uk-fixed-deposit',
      name: 'Depósito a prazo / conta poupança (FSCS)',
      currency: 'GBP',
      issuer: 'Bancos do Reino Unido',
      risk: 'zero',
      riskLabel: 'Risco zero (coberto pelo FSCS até £ 85 mil)',
      yieldBasis: 'AER anual divulgada pelo banco',
      referenceYieldPct: 4.5,
      liquidity: 'Vencimento (1 mês a 2 anos); algumas contas com acesso imediato',
      dailyAccrual: false,
      minimum: '£ 1',
      residency: 'Conta em banco britânico',
      notes: 'Contas "easy access" rendem menos mas permitem resgate imediato.',
    },
    {
      id: 'gbp-mmf',
      name: 'Money Market Fund / ETF monetário em GBP',
      currency: 'GBP',
      issuer: 'Gestoras britânicas',
      risk: 'baixo',
      riskLabel: 'Baixo risco',
      yieldBasis: ' taxa overnight do mercado britânico',
      referenceYieldPct: 4.2,
      liquidity: 'D+0 ou D+1',
      dailyAccrual: true,
      minimum: '1 cota do ETF',
      residency: 'Acessível via corretoras europeias',
      notes: 'Forma prática de render em GBP sem travar o dinheiro.',
    },
  ],
}

const JPY: CurrencyInvestmentProfile = {
  currency: 'JPY',
  currencyName: 'Iene Japonês',
  riskFreeRateName: 'JGBs / depósitos',
  riskFreeReferencePct: 0.8,
  depositGuarantee: 'DICJ cobre até ¥ 10 milhões por banco',
  summary:
    'O iene tem juros historicamente baixos: o ganho principal vem da variação cambial, não do rendimento. ' +
    'Ainda assim há JGBs de curtíssimo prazo e fundos monetários.',
  instruments: [
    {
      id: 'jp-tbill',
      name: 'T-Bills do Japão (Financing Bills)',
      currency: 'JPY',
      issuer: 'Governo do Japão',
      risk: 'zero',
      riskLabel: 'Risco zero (soberano)',
      yieldBasis: 'Leilão semanal',
      referenceYieldPct: 0.8,
      liquidity: 'Vencimento ( até 1 ano)',
      dailyAccrual: false,
      minimum: '¥ 10.000 (via corretora)',
      residency: 'Corretoras japonesas/internacionais',
      notes: 'Rendimento pequeno; usado mais como estacionamento de caixa.',
    },
    {
      id: 'jp-mmf',
      name: 'Money Reserve Fund (MRF)',
      currency: 'JPY',
      issuer: 'Gestoras japonesas',
      risk: 'baixo',
      riskLabel: 'Baixo risco',
      yieldBasis: 'Call rate do mercado japonês',
      referenceYieldPct: 0.6,
      liquidity: 'D+0',
      dailyAccrual: true,
      minimum: '¥ 1',
      residency: 'Conta em corretora japonesa',
      notes: 'Equivalente ao fundo DI no Japão; rendimento diário.',
    },
  ],
}

const CHF: CurrencyInvestmentProfile = {
  currency: 'CHF',
  currencyName: 'Franco Suíço',
  riskFreeRateName: 'SNB / títulos da Confederação',
  riskFreeReferencePct: 0.5,
  depositGuarantee: 'esisuisse cobre até CHF 100 mil por banco',
  summary:
    'O franco suíço historicamente rende pouco (ou negativo) — costuma ser reserva de valor, não renda passiva.',
  instruments: [
    {
      id: 'ch-bonds',
      name: 'Títulos da Confederação Suíça',
      currency: 'CHF',
      issuer: 'Confederação Suíça',
      risk: 'zero',
      riskLabel: 'Risco zero (soberano)',
      yieldBasis: 'Leilão público',
      referenceYieldPct: 0.5,
      liquidity: 'Vencimento ou secundário',
      dailyAccrual: false,
      minimum: 'CHF 1.000',
      residency: 'Corretoras suíças/internacionais',
      notes: 'Rendimento muito baixo; em períodos recentes chegou a ser negativo.',
    },
    {
      id: 'ch-mmf',
      name: 'Money Market Fund em CHF',
      currency: 'CHF',
      issuer: 'Gestoras suíças',
      risk: 'baixo',
      riskLabel: 'Baixo risco',
      yieldBasis: 'SARON (taxa overnight suíça)',
      referenceYieldPct: 0.4,
      liquidity: 'D+0',
      dailyAccrual: true,
      minimum: 'CHF 1',
      residency: 'Acessível via corretoras europeias',
      notes: 'Opção prática para estacionar CHF com liquidez diária.',
    },
  ],
}

export const INVESTMENT_PROFILES: CurrencyInvestmentProfile[] = [
  BRL, USD, EUR, GBP, JPY, CHF,
]

export function getInvestmentProfile(currency: string): CurrencyInvestmentProfile {
  const code = currency.toUpperCase()
  return INVESTMENT_PROFILES.find(p => p.currency === code) || BRL
}

export function getInstrumentById(id: string): PassiveInstrument | undefined {
  for (const profile of INVESTMENT_PROFILES) {
    const found = profile.instruments.find(i => i.id === id)
    if (found) return found
  }
  return undefined
}

export function simulateInstrument(
  instrument: PassiveInstrument,
  amount: number,
  days: number
): { finalValue: number; gain: number; effectivePct: number } {
  const annual = instrument.referenceYieldPct / 100
  let finalValue: number
  if (instrument.dailyAccrual) {
    finalValue = amount * Math.pow(1 + annual / 365, days)
  } else {
    finalValue = amount * (1 + annual * days / 365)
  }
  const gain = finalValue - amount
  const effectivePct = amount > 0 ? (gain / amount) * 100 : 0
  return { finalValue, gain, effectivePct }
}