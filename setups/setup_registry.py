"""Radar setup registry."""

from __future__ import annotations

from setups.asia_sweep_reversal import AsiaSweepReversalSetup
from setups.breakout_fibo_pullback import BreakoutFiboPullbackSetup
from setups.breakout_retest_fibo import BreakoutRetestFiboSetup
from setups.eqh_eql_sweep import EqhEqlSweepSetup
from setups.failed_choch_trap import FailedChochTrapSetup
from setups.htf_liquidity_target import HtfLiquidityTargetSetup
from setups.liquidity_grab_expansion import LiquidityGrabExpansionSetup
from setups.london_ny_continuation import LondonNyContinuationSetup
from setups.london_ny_fakeout import LondonNyFakeoutSetup
from setups.news_spike_fade import NewsSpikeFadeSetup
from setups.pdh_pdl_raid import PdhPdlRaidSetup
from setups.premium_discount_entry import PremiumDiscountEntrySetup
from setups.range_midline_reclaim import RangeMidlineReclaimSetup
from setups.range_to_big_buy import RangeToBigBuySetup
from setups.range_to_big_sell import RangeToBigSellSetup
from setups.session_open_expansion import SessionOpenExpansionSetup
from setups.spike_continuation import SpikeContinuationSetup
from setups.spike_fakeout_reversal import SpikeFakeoutReversalSetup
from setups.stop_hunt_v_reversal import StopHuntVReversalSetup
from setups.trend_reload import TrendReloadSetup


class SetupRegistry:
    def __init__(self) -> None:
        self._setups = {
            "RANGE_TO_BIG_BUY": RangeToBigBuySetup(),
            "RANGE_TO_BIG_SELL": RangeToBigSellSetup(),
            "ASIA_SWEEP_REVERSAL": AsiaSweepReversalSetup(),
            "LONDON_NY_FAKEOUT": LondonNyFakeoutSetup(),
            "SPIKE_FAKEOUT_REVERSAL": SpikeFakeoutReversalSetup(),
            "SPIKE_CONTINUATION": SpikeContinuationSetup(),
            "BREAKOUT_FIBO_PULLBACK": BreakoutFiboPullbackSetup(),
            "TREND_RELOAD": TrendReloadSetup(),
            "FAILED_CHOCH_TRAP": FailedChochTrapSetup(),
            "LIQUIDITY_GRAB_EXPANSION": LiquidityGrabExpansionSetup(),
            "RANGE_MIDLINE_RECLAIM": RangeMidlineReclaimSetup(),
            "PDH_PDL_RAID": PdhPdlRaidSetup(),
            "EQH_EQL_SWEEP": EqhEqlSweepSetup(),
            "NEWS_SPIKE_FADE": NewsSpikeFadeSetup(),
            "STOP_HUNT_V_REVERSAL": StopHuntVReversalSetup(),
            "BREAKOUT_RETEST_FIBO": BreakoutRetestFiboSetup(),
            "SESSION_OPEN_EXPANSION": SessionOpenExpansionSetup(),
            "LONDON_NY_CONTINUATION": LondonNyContinuationSetup(),
            "PREMIUM_DISCOUNT_ENTRY": PremiumDiscountEntrySetup(),
            "HTF_LIQUIDITY_TARGET": HtfLiquidityTargetSetup(),
        }

    def get(self, source: str):
        return self._setups[source]

    def active(self, sources: list[str]):
        return [self._setups[s] for s in sources if s in self._setups]
