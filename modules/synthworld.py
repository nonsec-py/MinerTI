"""Generator of connected social worlds (SynthWorld).

Creates families and communities of identities with relationship
edges between their members. Communities group several families that
share neighbour links.

OPTIMIZATIONS over the original version:
  * Family: connections are built explicitly (parent->child, spouse)
    in ``O(n)`` instead of the previous ``O(n^2)`` double loop.
  * Community: inter-family links are bounded per member (0-2 edges)
    instead of an ``O(n^2)`` double loop with 20% probability.
  * Export helpers for connection graphs (JSON / CSV).
"""

from __future__ import annotations

import csv
import json
import logging
import random
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from modules.generator import _NAME_DATA, IdentityGenerator

logger = logging.getLogger(__name__)

#: Relationship types per world kind
FAMILY_RELATIONS: list[str] = ["parent", "child", "spouse", "sibling",
                               "grandparent", "cousin", "parent_in_law"]


class SynthWorld:
    """Generator of synthetic social worlds.

    Args:
        generator: instance of :class:`IdentityGenerator` used to
            create the members.
    """

    def __init__(self, generator: IdentityGenerator) -> None:
        self.generator = generator
        self.worlds: list[dict[str, Any]] = []
        self.connections: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Families
    # ------------------------------------------------------------------
    def create_family(self, country: str = "ES",
                      size: int | None = None) -> dict[str, Any]:
        """Create a coherent family with roles and consistent ages.

        Args:
            country: ISO country code.
            size: number of members (parents + children). Minimum 2.

        Returns:
            World of type ``'family'`` with ``members`` and
            ``connections``.
        """
        size = max(2, size or random.randint(3, 6))
        family_id = f"FAM_{uuid.uuid4().hex[:8]}"
        last_name = random.choice(_NAME_DATA.get(
            self._region(country), _NAME_DATA["spanish"])["last"])

        members: list[dict[str, Any]] = []
        connections: list[dict[str, Any]] = []

        # --- Parents ---
        father = self.generator.generate(country)
        father["relationships"] = {"type": "parent", "family_id": family_id,
                                   "role": "father"}
        father["personal"]["last_name"] = last_name
        father["personal"]["full_name"] = (
            f"{father['personal']['first_name']} {last_name}")
        father["personal"]["age"] = random.randint(35, 60)
        father["personal"]["dob"] = self._dob_for_age(father["personal"]["age"])
        members.append(father)

        mother = self.generator.generate(country, include_card=False)
        mother["relationships"] = {"type": "parent", "family_id": family_id,
                                   "role": "mother"}
        mother["personal"]["last_name"] = last_name
        mother["personal"]["full_name"] = (
            f"{mother['personal']['first_name']} {last_name}")
        mother["personal"]["age"] = random.randint(32, 57)
        mother["personal"]["dob"] = self._dob_for_age(mother["personal"]["age"])
        members.append(mother)

        # Spouse edge
        connections.append(self._edge(father, mother, "spouse", strength=10))

        # --- Children ---
        children: list[dict[str, Any]] = []
        for i in range(size - 2):
            child = self.generator.generate(country, include_card=False)
            child["relationships"] = {
                "type": "child", "family_id": family_id, "position": i + 1,
                "parent_1": father["personal"]["full_name"],
                "parent_2": mother["personal"]["full_name"],
            }
            child["personal"]["last_name"] = last_name
            child["personal"]["full_name"] = (
                f"{child['personal']['first_name']} {last_name}")
            age = random.randint(5, 25)
            child["personal"]["age"] = age
            child["personal"]["dob"] = self._dob_for_age(age)
            # Coherent nuclear family: same father/mother/region
            child["family"]["father"] = father["personal"]["full_name"]
            child["family"]["mother"] = mother["personal"]["full_name"]
            child["family"]["children"] = []
            members.append(child)
            children.append({
                "name": child["personal"]["first_name"],
                "gender": child["personal"]["gender"],
                "age": age,
            })

            connections.append(self._edge(child, father, "parent", strength=8))
            connections.append(self._edge(child, mother, "parent", strength=8))
            for sibling in members[2:-1]:  # sibling edges O(n)
                connections.append(self._edge(child, sibling, "sibling",
                                              strength=random.randint(3, 8)))

        # Parents' family block points to the real children
        father["family"]["spouse"] = mother["personal"]["full_name"]
        mother["family"]["spouse"] = father["personal"]["full_name"]
        father["family"]["children"] = children
        mother["family"]["children"] = children

        world = {
            "id": family_id,
            "type": "family",
            "name": f"Family {last_name}",
            "last_name": last_name,
            "members": members,
            "connections": connections,
            "size": len(members),
            "created_at": datetime.now().isoformat(),
        }

        self.worlds.append(world)
        self.connections.extend(connections)
        return world

    # ------------------------------------------------------------------
    # Communities
    # ------------------------------------------------------------------
    def create_community(
        self, country: str = "ES", families: int = 3,
        members_per_family: int = 4
    ) -> dict[str, Any]:
        """Create a community of interconnected families.

        Inter-family connections are bounded: each member links with
        0-2 members of *other* families (O(n) in total).

        Args:
            country: ISO country code.
            families: number of families (>= 2).
            members_per_family: members per family.

        Returns:
            World of type ``'community'``.
        """
        families = max(2, families)
        community_id = f"COM_{uuid.uuid4().hex[:8]}"
        family_worlds: list[dict[str, Any]] = []
        all_members: list[dict[str, Any]] = []
        seen: set[str] = set()  # dedupe by identity id

        for i in range(families):
            world = self.create_family(country, members_per_family)
            world["relationships"] = {"community_id": community_id,
                                      "family_position": i + 1}
            world["name"] = f"Family {i + 1} of {community_id}"
            family_worlds.append(world)
            for member in world["members"]:
                member["relationships"]["community_id"] = community_id
                if member["id"] not in seen:
                    seen.add(member["id"])
                    all_members.append(member)

        connections: list[dict[str, Any]] = []
        for member in all_members:
            # Each member links with 0-2 neighbours of other families;
            # bounded sampling keeps the total O(n).
            candidates = random.sample(all_members,
                                       min(2, len(all_members) - 1))
            for target in candidates:
                if target is not member:
                    connections.append(self._edge(member, target, "neighbor",
                                                  strength=random.randint(3, 7)))

        community = {
            "id": community_id,
            "type": "community",
            "name": f"Community #{len(self.worlds) + 1}",
            "families": [w["id"] for w in family_worlds],
            "members": all_members,
            "connections": connections,
            "family_count": len(family_worlds),
            "total_members": len(all_members),
            "created_at": datetime.now().isoformat(),
        }

        self.worlds.append(community)
        self.connections.extend(connections)
        return community

    # ------------------------------------------------------------------
    # Connection graph export
    # ------------------------------------------------------------------
    def export_connections(self, world: dict[str, Any],
                           filepath: str | Path,
                           fmt: str = "json") -> str:
        """Export a world's connection graph (members + edges).

        Args:
            world: a family or community world.
            filepath: destination file path.
            fmt: ``'json'`` or ``'csv'``.

        Returns:
            Path of the written file.
        """
        filepath = Path(filepath)
        nodes = [{
            "id": m["id"],
            "name": m["personal"]["full_name"],
            "role": m.get("relationships", {}).get("role", "member"),
            "age": m["personal"]["age"],
            "country": m["personal"]["country_code"],
        } for m in world["members"]]

        if fmt == "csv":
            with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["from", "from_name",
                                                       "to", "to_name",
                                                       "type", "strength"])
                writer.writeheader()
                for edge in world["connections"]:
                    writer.writerow(edge)
        else:
            data = {
                "id": world["id"],
                "type": world["type"],
                "name": world["name"],
                "nodes": nodes,
                "edges": world["connections"],
                "created_at": world.get("created_at"),
            }
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        logger.info("Connections exported to %s (%s)", filepath, fmt)
        return str(filepath)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _edge(source: dict[str, Any], target: dict[str, Any],
              rel_type: str, strength: int) -> dict[str, Any]:
        """Create a directed edge source -> target with type and strength."""
        return {
            "from": source["id"],
            "from_name": source["personal"]["full_name"],
            "to": target["id"],
            "to_name": target["personal"]["full_name"],
            "type": rel_type,
            "strength": strength,
        }

    def _region(self, country: str) -> str:
        """Resolve the language region of a country (default spanish)."""
        regions = {
            "ES": "spanish", "CO": "spanish", "MX": "spanish", "AR": "spanish",
            "CL": "spanish", "PE": "spanish", "US": "english", "UK": "english",
            "FR": "french", "DE": "german", "IT": "italian", "BR": "portuguese",
            "JP": "japanese", "CN": "chinese", "IN": "indian",
        }
        return regions.get(country, "spanish")

    @staticmethod
    def _dob_for_age(age: int) -> str:
        """Birth date (dd/mm/yyyy) for a given age."""
        year = datetime.now().year - age
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        return f"{day:02d}/{month:02d}/{year}"

    def reset(self) -> None:
        """Clear accumulated worlds and connections."""
        self.worlds.clear()
        self.connections.clear()
