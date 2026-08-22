import asyncio, json
from collections import defaultdict
from uuid import uuid4
from pydantic import BaseModel
from langgraph.graph import END, START, StateGraph
from ..config import RESEARCH_DEPTH, Settings
from ..llm import LLMClient
from ..models import CreativeDirection, EvidenceReference, NormalizedSignal, Opportunity, ResearchPlan, ResearchQuery, ResearchRequest, ResearchRunResult, RunStatus, ScoreBreakdown, SignalAttributes
from ..prompts.query_planner import SYSTEM as QUERY_SYSTEM
from ..prompts.signal_extractor import SYSTEM as EXTRACT_SYSTEM
from ..prompts.opportunity_explainer import SYSTEM as EXPLAIN_SYSTEM
from ..prompts.creative_directions import SYSTEM as CREATIVE_SYSTEM
from ..prompts.trend_interpreter import SYSTEM as TREND_SYSTEM
from ..services.clustering import cluster_signals
from ..services.deduplication import deduplicate
from ..services.embeddings import EmbeddingService
from ..services.normalization import normalize_signal
from ..services.provenance import evidence_for, validate_ids
from ..services.scoring import score_trend
from ..services.creative_validation import max_similarity
from ..sources import GoogleShoppingAdapter, GoogleTrendsAdapter, YouTubeAdapter
from ..streaming.events import broker
from .state import ResearchState

class ExtractionBatch(BaseModel): items: list[NormalizedSignal]
class Explanation(BaseModel):
    what_is_happening: str; why_interesting: str; commercial_reasoning: str; what_to_explore_next: str
class DirectionBatch(BaseModel): directions: list[CreativeDirection]
class TrendInterpretation(BaseModel):
    name: str; recurring_attributes: SignalAttributes; pattern_description: str

SOURCE_QUERY_FALLBACKS = {
    "search_trends": (
        "{topic}",
        "{topic} trends",
        "{topic} styles",
        "{topic} ideas",
        "{topic} demand",
        "{topic} themes",
        "{topic} decor",
        "{topic} inspiration",
    ),
    "social": (
        "{topic}",
        "{topic} inspiration",
        "{topic} process",
        "{topic} tutorial",
        "{topic} ideas",
        "{topic} styles",
        "{topic} artwork",
        "{topic} creative process",
    ),
    "marketplace": (
        "{topic}",
        "{topic} wall art",
        "{topic} prints",
        "{topic} decor",
        "{topic} artwork",
        "{topic} gifts",
        "{topic} canvas",
        "{topic} poster",
    ),
}


def balance_research_plan(plan: ResearchPlan, request: ResearchRequest, queries_per_source: int) -> ResearchPlan:
    topic_parts = [request.exploration.strip().rstrip(".?!")]
    if request.category:
        topic_parts.append(request.category.strip())
    topic = " ".join(dict.fromkeys(part for part in topic_parts if part))
    balanced = []

    for source_type, templates in SOURCE_QUERY_FALLBACKS.items():
        seen = set()
        candidates = [query for query in plan.queries if query.source_type == source_type]
        for candidate in candidates:
            key = " ".join(candidate.query.lower().split())
            if not key or key in seen:
                continue
            seen.add(key)
            balanced.append(candidate)
            if len(seen) == queries_per_source:
                break

        for template in templates:
            if len(seen) == queries_per_source:
                break
            query_text = template.format(topic=topic)
            key = " ".join(query_text.lower().split())
            if key in seen:
                continue
            seen.add(key)
            balanced.append(
                ResearchQuery(
                    query=query_text,
                    source_type=source_type,
                    rationale="Deterministic source-coverage fallback.",
                )
            )

    return plan.model_copy(update={"queries": balanced})


class ResearchGraph:
    def __init__(self, settings: Settings, repository, llm=None, adapters=None, embeddings=None):
        self.settings=settings; self.repository=repository; self.llm=llm or LLMClient(settings.llm_api_key,settings.llm_model,settings.llm_base_url); self.embeddings=embeddings or EmbeddingService(settings.embedding_model)
        self.adapters=adapters or [GoogleTrendsAdapter(settings.serpapi_api_key,timeout=settings.http_timeout_seconds,retries=settings.http_max_retries),YouTubeAdapter(settings.youtube_api_key,timeout=settings.http_timeout_seconds,retries=settings.http_max_retries),GoogleShoppingAdapter(settings.serpapi_api_key,timeout=settings.http_timeout_seconds,retries=settings.http_max_retries)]
        g=StateGraph(ResearchState)
        for name in ("validate_request","plan_research","collect_sources","extract_signals","normalize_and_dedupe","embed_and_cluster","corroborate","score_and_rank","explain_opportunities","generate_creative_directions","finalize_run"): g.add_node(name,getattr(self,name))
        g.add_edge(START,"validate_request")
        names=("validate_request","plan_research","collect_sources","extract_signals","normalize_and_dedupe","embed_and_cluster","corroborate","score_and_rank","explain_opportunities","generate_creative_directions","finalize_run")
        for a,b in zip(names,names[1:]): g.add_edge(a,b)
        g.add_edge("finalize_run",END); self.graph=g.compile()
    def emit(self,state,event,message,data=None): broker.emit(state["run_id"],event,message,data)
    async def validate_request(self,state): self.emit(state,"research_started","Research started"); return {"status":"running"}
    async def plan_research(self,state):
        request=state["request"]; depth=RESEARCH_DEPTH[request.research_depth.value]
        plan,usage=await self.llm.structured(QUERY_SYSTEM,json.dumps({"request":request.model_dump(mode="json"),"queries_per_source":depth["queries_per_source"]}),ResearchPlan)
        plan=balance_research_plan(plan,request,depth["queries_per_source"])
        self.emit(state,"queries_generated",f"{len(plan.queries)} research queries generated",{"count":len(plan.queries)}); return {"research_plan":plan,"usage":{"llm_calls":1,"input_tokens":usage.get("prompt_tokens",0),"output_tokens":usage.get("completion_tokens",0)}}
    async def collect_sources(self,state):
        depth=RESEARCH_DEPTH[state["request"].research_depth.value]
        grouped=defaultdict(list)
        for q in state["research_plan"].queries:
            if len(grouped[q.source_type]) < depth["queries_per_source"]: grouped[q.source_type].append(q.query)
        async def run(adapter):
            self.emit(state,"source_started",f"{adapter.name} started",{"source":adapter.name})
            try:
                items=await adapter.search(grouped[adapter.source_type],market=state["request"].target_market,max_results=depth["results_per_query"]); self.emit(state,"source_completed",f"{adapter.name} collected {len(items)} signals",{"source":adapter.name,"count":len(items)}); return adapter,items,None
            except Exception as e: self.emit(state,"source_failed",f"{adapter.name} unavailable — continuing with remaining sources",{"source":adapter.name,"error":type(e).__name__}); return adapter,[],e
        results=await asyncio.gather(*(run(a) for a in self.adapters)); signals=[x for _,items,_ in results for x in items][:depth["max_raw_signals"]]; errors=[{"source":a.name,"error":str(e)} for a,_,e in results if e]
        succeeded={x.source_type for x in signals}
        if len(succeeded)<2: raise RuntimeError("INSUFFICIENT_SOURCE_DIVERSITY: fewer than two independent source types succeeded")
        usage=state.get("usage",{}).copy()
        for adapter,_,error in results: usage[f"{adapter.name}_calls"]=len(grouped[adapter.source_type]) if not error else 0
        self.emit(state,"signals_collected",f"{len(signals)} real signals collected",{"count":len(signals)}); return {"raw_signals":signals,"source_errors":errors,"usage":usage}
    async def extract_signals(self,state):
        self.emit(state,"signal_extraction_started","Extracting semantic attributes"); items=[]; usage=state.get("usage",{}).copy()
        for i in range(0,len(state["raw_signals"]),12):
            batch=state["raw_signals"][i:i+12]; payload=[{"signal_id":x.id,"title":x.title,"description":x.description,"source":x.source_name} for x in batch]
            try:
                result,u=await self.llm.structured(EXTRACT_SYSTEM,json.dumps(payload),ExtractionBatch); items.extend(result.items); usage["llm_calls"]=usage.get("llm_calls",0)+1; usage["input_tokens"]=usage.get("input_tokens",0)+u.get("prompt_tokens",0); usage["output_tokens"]=usage.get("output_tokens",0)+u.get("completion_tokens",0)
            except Exception: continue
        valid_ids={x.id for x in state["raw_signals"]}; items=[x for x in items if x.signal_id in valid_ids]
        return {"normalized_signals":items,"usage":usage}
    async def normalize_and_dedupe(self,state):
        raw=deduplicate(state["raw_signals"]); keep={x.id for x in raw}; normalized=[normalize_signal(x) for x in state["normalized_signals"] if x.signal_id in keep]
        self.emit(state,"signals_normalized",f"{len(normalized)} signals normalized",{"before":len(state["raw_signals"]),"after":len(normalized)}); return {"raw_signals":raw,"normalized_signals":normalized}
    async def embed_and_cluster(self,state):
        self.emit(state,"clustering_started","Semantic clustering started"); vectors=await asyncio.to_thread(self.embeddings.embed,[x.canonical_text for x in state["normalized_signals"]]); trends=cluster_signals(state["normalized_signals"],state["raw_signals"],vectors,self.settings.cluster_distance_threshold,self.settings.min_cluster_signals,self.settings.min_corroborating_source_types)
        norm={x.signal_id:x for x in state["normalized_signals"]}; raw={x.id:x for x in state["raw_signals"]}; interpreted=[]; usage=state.get("usage",{}).copy()
        for trend in trends:
            payload={"signals":[{"title":raw[sid].title,"source":raw[sid].source_name,"attributes":norm[sid].attributes.model_dump()} for sid in trend.signal_ids if sid in raw and sid in norm]}
            try:
                result,u=await self.llm.structured(TREND_SYSTEM,json.dumps(payload),TrendInterpretation); trend=trend.model_copy(update={"name":result.name,"recurring_attributes":result.recurring_attributes}); usage["llm_calls"]=usage.get("llm_calls",0)+1; usage["input_tokens"]=usage.get("input_tokens",0)+u.get("prompt_tokens",0); usage["output_tokens"]=usage.get("output_tokens",0)+u.get("completion_tokens",0)
            except Exception: pass
            interpreted.append(trend)
        trends=interpreted
        self.emit(state,"clusters_identified",f"{len(trends)} semantic clusters identified",{"count":len(trends)}); return {"trend_candidates":trends,"usage":usage}
    async def corroborate(self,state):
        trends=[x for x in state["trend_candidates"] if x.corroborated]; self.emit(state,"trends_corroborated",f"{len(trends)} cross-source patterns corroborated",{"count":len(trends)}); return {"trend_candidates":trends}
    async def score_and_rank(self,state):
        scored=[(x,score_trend(x,state["raw_signals"],state["trend_candidates"])) for x in state["trend_candidates"]]; scored.sort(key=lambda x:x[1].overall_opportunity,reverse=True); state["_scores"]={x.id:s for x,s in scored}; chosen=[x for x,_ in scored[:state["request"].opportunity_count]]
        self.emit(state,"opportunities_scored",f"{len(chosen)} opportunities scored",{"count":len(chosen)}); return {"trend_candidates":chosen,"_scores":state["_scores"]}
    async def explain_opportunities(self,state):
        self.emit(state,"opportunity_explanation_started","Writing evidence-grounded explanations"); opportunities=[]
        usage=state.get("usage",{}).copy()
        for trend in state["trend_candidates"]:
            evidence=evidence_for(trend,state["raw_signals"],state["normalized_signals"]); score=state["_scores"][trend.id]
            explanation,u=await self.llm.structured(EXPLAIN_SYSTEM,json.dumps({"trend":trend.model_dump(mode="json"),"scores":score.model_dump(),"evidence":[x.model_dump(mode="json") for x in evidence]}),Explanation); usage["llm_calls"]=usage.get("llm_calls",0)+1; usage["input_tokens"]=usage.get("input_tokens",0)+u.get("prompt_tokens",0); usage["output_tokens"]=usage.get("output_tokens",0)+u.get("completion_tokens",0)
            if not validate_ids(trend,evidence): raise RuntimeError("INVALID_PROVENANCE")
            opportunities.append(Opportunity(id=f"opp_{uuid4().hex}",trend_id=trend.id,title=trend.name,recurring_attributes=trend.recurring_attributes,scores=score,evidence=evidence,creative_directions=[],**explanation.model_dump()))
        return {"opportunities":opportunities,"usage":usage}
    async def generate_creative_directions(self,state):
        self.emit(state,"creative_generation_started","Generating original creative directions"); output=[]; usage=state.get("usage",{}).copy(); normalized={x.signal_id:x for x in state["normalized_signals"]}
        for opp in state["opportunities"]:
            prompt=json.dumps({"opportunity":opp.title,"attributes":opp.recurring_attributes.model_dump(),"source_titles":[x.title for x in opp.evidence]}); result,u=await self.llm.structured(CREATIVE_SYSTEM,prompt,DirectionBatch)
            source_texts=[normalized[x.signal_id].canonical_text for x in opp.evidence if x.signal_id in normalized]
            if source_texts and result.directions:
                vectors=await asyncio.to_thread(self.embeddings.embed,source_texts+[x.concept for x in result.directions]); source_vectors=vectors[:len(source_texts)]; too_close=any(max_similarity(v,source_vectors)>self.settings.creative_max_source_similarity for v in vectors[len(source_texts):])
                if too_close: result,u=await self.llm.structured(CREATIVE_SYSTEM,prompt+"\nRegenerate with greater conceptual and compositional distance from every source title.",DirectionBatch)
            usage["llm_calls"]=usage.get("llm_calls",0)+1; usage["input_tokens"]=usage.get("input_tokens",0)+u.get("prompt_tokens",0); usage["output_tokens"]=usage.get("output_tokens",0)+u.get("completion_tokens",0)
            if len(result.directions)!=3: raise RuntimeError("Creative generation did not return exactly three directions")
            output.append(opp.model_copy(update={"creative_directions":result.directions}))
        return {"opportunities":output,"usage":usage}
    async def finalize_run(self,state):
        status="partial" if state.get("source_errors") or not state.get("opportunities") else "completed"; return {"status":status}
    async def run(self,run_id: str,request: ResearchRequest):
        try:
            await self.repository.update(run_id,status="running",stage="research")
            state=await self.graph.ainvoke({"run_id":run_id,"request":request,"research_plan":None,"raw_signals":[],"normalized_signals":[],"trend_candidates":[],"opportunities":[],"source_errors":[],"usage":{},"status":"running","_scores":{}})
            summary={"signals":len(state.get("raw_signals",[])),"clusters":len(state.get("trend_candidates",[])),"opportunities":len(state.get("opportunities",[]))}
            if not state.get("opportunities"):
                summary["warning"]="No pattern met the cross-source corroboration threshold."
            result=ResearchRunResult(run_id=run_id,status=RunStatus(state["status"]),stage="complete",plan=state.get("research_plan"),opportunities=state.get("opportunities",[]),source_errors=state.get("source_errors",[]),usage=state.get("usage",{}),summary=summary)
            await self.repository.finalize(state,result); self.emit(state,"research_completed","Research complete",result.summary)
        except Exception as e:
            await self.repository.update(run_id,status="failed",stage="failed",error=str(e)); broker.emit(run_id,"research_failed",str(e),{"error_type":type(e).__name__})
