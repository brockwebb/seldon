from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import yaml
from pydantic import BaseModel, model_validator


class PropertyDef(BaseModel):
    """Definition of a single property on an artifact type."""
    description: str = ""
    required: bool = False
    category: str = "documentation"
    #: The closed vocabulary of the property, when it has one (SEL-097: a `precedes` edge's `kind`, AD-034-R48).
    #: `None` is free text, which is every property declared before 0.5.
    values: Optional[List[str]] = None
    #: How an absent value reads. Declared beside `values` so a reader never invents the default itself.
    default: Optional[str] = None

    @model_validator(mode="after")
    def set_category_from_required(self) -> "PropertyDef":
        if self.required:
            self.category = "required"
        return self

    @model_validator(mode="after")
    def default_is_a_value(self) -> "PropertyDef":
        # A default outside the vocabulary would make every absent value read as one the writer refuses.
        if self.default is not None and self.values is not None and self.default not in self.values:
            raise ValueError(f"default {self.default!r} is not one of the declared values {self.values}")
        return self


class RelationshipConfig(BaseModel):
    """Schema for one relationship type.

    `cardinality` and `inverse` are declarative metadata: nothing in the writer
    consults them, because the writer stores exactly one direction and never
    deduplicates. They exist so the read name a query or renderer uses
    (`preceded_by` for `precedes`) is declared in the domain rather than
    hardcoded in whichever module happened to need it first (AD-029).

    `properties` declares what may be stored *on the edge*. Declaring it is
    opt-in: a relationship type that declares no properties accepts any, which
    is what keeps pre-AD-029 edges (`assumes` carries `topic` and `strength`,
    undeclared) valid. A type that declares a schema is validated against it.
    """

    from_types: List[str]
    to_types: List[str]
    cardinality: str = "many_to_many"
    inverse: Optional[str] = None
    properties: Dict[str, PropertyDef] = {}


class ArtifactTypeConfig(BaseModel):
    """Schema for an artifact type including its property definitions."""
    properties: Dict[str, PropertyDef] = {}


class DomainConfig(BaseModel):
    domain: str
    version: str
    artifact_types: Dict[str, ArtifactTypeConfig]
    relationship_types: Dict[str, RelationshipConfig]
    state_machines: Dict[str, Dict[str, List[str]]]

    @model_validator(mode="after")
    def validate_state_machines_reference_known_types(self) -> "DomainConfig":
        for artifact_type in self.state_machines:
            if artifact_type not in self.artifact_types:
                raise ValueError(
                    f"State machine defined for unknown artifact type: {artifact_type}"
                )
        return self

    @model_validator(mode="after")
    def validate_inverse_names_do_not_collide(self) -> "DomainConfig":
        """An inverse read-name must not also be a stored relationship type.

        `preceded_by` is a *view* of `precedes`. If some later edit declared it
        as its own relationship type too, half the codebase would traverse the
        stored edge and half would traverse a second, separately-written one,
        and the two would silently disagree. Cheaper to forbid at load time.
        """
        for rel_type, rel_config in self.relationship_types.items():
            inverse = rel_config.inverse
            if inverse and inverse in self.relationship_types:
                raise ValueError(
                    f"Relationship '{rel_type}' declares inverse '{inverse}', "
                    f"which is itself a declared relationship type. An inverse "
                    f"is a read-name only and is never stored."
                )
        return self

    def get_initial_state(self, artifact_type: str) -> str:
        """Return the first key in the state machine (always 'proposed')."""
        sm = self.state_machines.get(artifact_type)
        if sm is None:
            return "proposed"
        return next(iter(sm))

    def get_required_properties(self, artifact_type: str) -> List[str]:
        """Return names of required properties for this artifact type."""
        type_config = self.artifact_types.get(artifact_type)
        if type_config is None:
            return []
        return [name for name, prop in type_config.properties.items() if prop.required]

    def get_documentation_properties(self, artifact_type: str) -> List[str]:
        """Return names of documentation (non-required) properties for this artifact type."""
        type_config = self.artifact_types.get(artifact_type)
        if type_config is None:
            return []
        return [name for name, prop in type_config.properties.items()
                if prop.category == "documentation"]

    def get_system_properties(self, artifact_type: str) -> List[str]:
        """Return names of system-managed (auto-populated) properties for this artifact type."""
        type_config = self.artifact_types.get(artifact_type)
        if type_config is None:
            return []
        return [name for name, prop in type_config.properties.items()
                if prop.category == "system"]

    def get_all_schema_properties(self, artifact_type: str) -> Dict[str, PropertyDef]:
        """Return all property definitions for this artifact type."""
        type_config = self.artifact_types.get(artifact_type)
        if type_config is None:
            return {}
        return dict(type_config.properties)

    def get_relationship_properties(self, rel_type: str) -> Dict[str, PropertyDef]:
        """Return the declared edge-property definitions for a relationship type.

        Args:
            rel_type: Relationship type name (lowercase, as declared).

        Returns:
            Mapping of property name to definition. Empty when the type declares
            no property schema, which means "any property is accepted".
        """
        rel_config = self.relationship_types.get(rel_type)
        if rel_config is None:
            return {}
        return dict(rel_config.properties)

    def get_relationship_inverse(self, rel_type: str) -> Optional[str]:
        """Return the declared read-name for traversing a relationship backwards.

        Args:
            rel_type: Relationship type name (lowercase, as declared).

        Returns:
            The inverse read-name, or None when the type declares none. The
            inverse is never stored as an edge — see :class:`RelationshipConfig`.
        """
        rel_config = self.relationship_types.get(rel_type)
        if rel_config is None:
            return None
        return rel_config.inverse


def load_domain_config(config_path: Path) -> DomainConfig:
    """Parse domain YAML file and return validated DomainConfig."""
    with open(config_path, "r") as f:
        raw = yaml.safe_load(f)
    return DomainConfig(**raw)


def validate_artifact_type(domain_config: DomainConfig, artifact_type: str) -> None:
    """Raise ValueError if artifact_type is not in the domain config."""
    if artifact_type not in domain_config.artifact_types:
        raise ValueError(
            f"Unknown artifact type: '{artifact_type}'. "
            f"Valid types: {sorted(domain_config.artifact_types)}"
        )


def validate_relationship(
    domain_config: DomainConfig,
    rel_type: str,
    from_type: str,
    to_type: str,
) -> None:
    """Raise ValueError if the relationship is not valid per domain config."""
    if rel_type not in domain_config.relationship_types:
        raise ValueError(
            f"Unknown relationship type: '{rel_type}'. "
            f"Valid types: {sorted(domain_config.relationship_types.keys())}"
        )
    rel_config = domain_config.relationship_types[rel_type]
    if from_type not in rel_config.from_types:
        raise ValueError(
            f"'{from_type}' cannot originate a '{rel_type}' relationship. "
            f"Valid from_types: {rel_config.from_types}"
            f"{_legal_alternatives(domain_config, rel_type, from_type, to_type)}"
        )
    if to_type not in rel_config.to_types:
        raise ValueError(
            f"'{to_type}' cannot target a '{rel_type}' relationship. "
            f"Valid to_types: {rel_config.to_types}"
            f"{_legal_alternatives(domain_config, rel_type, from_type, to_type)}"
        )


def _legal_alternatives(
    domain_config: DomainConfig, rel_type: str, from_type: str, to_type: str,
) -> str:
    """Name the relationship types under which ``from_type -> to_type`` IS legal.

    The refusal alone tells the operator what they cannot write; this tells them
    what they probably meant. The case that motivated it (SEL-007): ordering one
    ResearchTask after another is `precedes`, not `depends_on`.

    Returns:
        A sentence starting with a space, or "" when no relationship type allows
        the pair.
    """
    legal = sorted(
        name for name, cfg in domain_config.relationship_types.items()
        if name != rel_type and from_type in cfg.from_types and to_type in cfg.to_types
    )
    if not legal:
        return ""
    return (
        f" A '{from_type}' -> '{to_type}' edge is legal as: "
        + ", ".join(f"'{name}'" for name in legal) + "."
    )


def validate_relationship_properties(
    domain_config: DomainConfig,
    rel_type: str,
    properties: Dict[str, object],
) -> None:
    """Raise ValueError if edge properties are not permitted for this type.

    Opt-in by declaration: a relationship type with no declared property schema
    accepts anything, so edges written before AD-029 are unaffected. A type that
    declares a schema accepts only the declared names, and every property it
    marks `required: true` must be present.

    Args:
        domain_config: Loaded domain configuration.
        rel_type: Relationship type name (lowercase, as declared).
        properties: Properties about to be written onto the edge.

    Raises:
        ValueError: If an undeclared property is present, or a required one is
            missing.
    """
    declared = domain_config.get_relationship_properties(rel_type)
    if not declared:
        return

    # `created_at` is stamped by seldon.core.graph.create_link on every edge and
    # is not part of any domain declaration.
    supplied = {k for k in properties if k != "created_at"}

    unknown = sorted(supplied - set(declared))
    if unknown:
        raise ValueError(
            f"'{rel_type}' does not accept propert{'ies' if len(unknown) > 1 else 'y'} "
            f"{unknown}. Declared: {sorted(declared)}"
        )

    missing = sorted(
        name for name, prop in declared.items()
        if prop.required and name not in supplied
    )
    if missing:
        raise ValueError(
            f"'{rel_type}' requires propert{'ies' if len(missing) > 1 else 'y'} {missing}."
        )

    # SEL-097 (AD-034-R48): a property with a closed vocabulary accepts only its declared values.
    for name in sorted(supplied):
        allowed = declared[name].values
        if allowed is not None and properties[name] not in allowed:
            raise ValueError(
                f"'{rel_type}' property '{name}' must be one of {allowed}; got {properties[name]!r}."
            )
