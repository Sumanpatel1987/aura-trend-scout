from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase): pass
class ResearchRunEntity(Base):
    __tablename__="research_runs"
    id: Mapped[str]=mapped_column(String,primary_key=True); request_json: Mapped[str]=mapped_column(Text); status: Mapped[str]=mapped_column(String); stage: Mapped[str]=mapped_column(String,default="pending"); created_at: Mapped[datetime]=mapped_column(DateTime); started_at: Mapped[datetime|None]=mapped_column(DateTime,nullable=True); completed_at: Mapped[datetime|None]=mapped_column(DateTime,nullable=True); error: Mapped[str|None]=mapped_column(Text,nullable=True); usage_json: Mapped[str]=mapped_column(Text,default="{}"); result_json: Mapped[str|None]=mapped_column(Text,nullable=True)
class RawSignalEntity(Base):
    __tablename__="raw_signals"; id: Mapped[str]=mapped_column(String,primary_key=True); run_id: Mapped[str]=mapped_column(ForeignKey("research_runs.id")); payload_json: Mapped[str]=mapped_column(Text)
class NormalizedSignalEntity(Base):
    __tablename__="normalized_signals"; signal_id: Mapped[str]=mapped_column(String,primary_key=True); run_id: Mapped[str]=mapped_column(ForeignKey("research_runs.id")); payload_json: Mapped[str]=mapped_column(Text)
class TrendEntity(Base):
    __tablename__="trends"; id: Mapped[str]=mapped_column(String,primary_key=True); run_id: Mapped[str]=mapped_column(ForeignKey("research_runs.id")); payload_json: Mapped[str]=mapped_column(Text)
class TrendSignalLink(Base):
    __tablename__="trend_signal_links"; trend_id: Mapped[str]=mapped_column(ForeignKey("trends.id"),primary_key=True); signal_id: Mapped[str]=mapped_column(ForeignKey("raw_signals.id"),primary_key=True)
class OpportunityEntity(Base):
    __tablename__="opportunities"; id: Mapped[str]=mapped_column(String,primary_key=True); run_id: Mapped[str]=mapped_column(ForeignKey("research_runs.id")); trend_id: Mapped[str]=mapped_column(String); payload_json: Mapped[str]=mapped_column(Text)
class CreativeDirectionEntity(Base):
    __tablename__="creative_directions"; id: Mapped[str]=mapped_column(String,primary_key=True); opportunity_id: Mapped[str]=mapped_column(ForeignKey("opportunities.id")); payload_json: Mapped[str]=mapped_column(Text)
