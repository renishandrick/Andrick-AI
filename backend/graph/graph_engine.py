import os
import json
import networkx as nx
from typing import Dict, List, Any, Optional
from backend.core.config import settings

class KnowledgeGraphEngine:
    def __init__(self, graph_path: Optional[str] = None):
        self.graph_dir = os.path.join("data", "graph")
        os.makedirs(self.graph_dir, exist_ok=True)
        self.graph_path = graph_path or os.path.join(self.graph_dir, "andrick_kg.json")
        self.graph = nx.Graph()
        self.nlp = None
        self._load_spacy()
        self.load_graph()

    def _load_spacy(self):
        try:
            import spacy
            self.nlp = spacy.load("en_core_web_sm")
        except Exception as e:
            print(f"[KnowledgeGraphEngine] Warning: Could not load SpaCy model en_core_web_sm ({e}). Graph extraction will use basic fallback.")
            self.nlp = None

    def load_graph(self):
        if os.path.exists(self.graph_path):
            try:
                with open(self.graph_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.graph = nx.node_link_graph(data)
            except Exception as e:
                print(f"[KnowledgeGraphEngine] Error loading graph from {self.graph_path}: {e}")
                self.graph = nx.Graph()

    def save_graph(self):
        try:
            data = nx.node_link_data(self.graph)
            with open(self.graph_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[KnowledgeGraphEngine] Error saving graph: {e}")

    def extract_and_add(self, doc_id: str, text_chunks: List[str]):
        """
        Extracts entities from text chunks and adds them to the Knowledge Graph
        linked to the document.
        """
        # Add document node
        self.graph.add_node(
            doc_id,
            id=doc_id,
            label=os.path.basename(doc_id),
            type="document",
            category="Document"
        )

        for chunk in text_chunks:
            entities = self._extract_entities(chunk)
            # Add entity nodes and connect to document
            for ent_text, ent_label in entities:
                ent_id = ent_text.lower().strip()
                if not ent_id or len(ent_id) < 2:
                    continue
                
                if not self.graph.has_node(ent_id):
                    self.graph.add_node(
                        ent_id,
                        id=ent_id,
                        label=ent_text,
                        type="entity",
                        category=ent_label
                    )
                
                # Edge between Document and Entity
                if self.graph.has_edge(doc_id, ent_id):
                    self.graph[doc_id][ent_id]["weight"] = self.graph[doc_id][ent_id].get("weight", 1) + 1
                else:
                    self.graph.add_edge(doc_id, ent_id, relation="mentions", weight=1)

            # Connect co-occurring entities in the same chunk
            for i in range(len(entities)):
                for j in range(i + 1, len(entities)):
                    ent1_id = entities[i][0].lower().strip()
                    ent2_id = entities[j][0].lower().strip()
                    if ent1_id != ent2_id and len(ent1_id) >= 2 and len(ent2_id) >= 2:
                        if self.graph.has_edge(ent1_id, ent2_id):
                            self.graph[ent1_id][ent2_id]["weight"] = self.graph[ent1_id][ent2_id].get("weight", 1) + 1
                        else:
                            self.graph.add_edge(ent1_id, ent2_id, relation="co_occurs", weight=1)

        self.save_graph()

    def _extract_entities(self, text: str) -> List[tuple]:
        """
        Returns list of (entity_text, entity_type) tuples.
        """
        entities = []
        if self.nlp:
            doc = self.nlp(text)
            for ent in doc.ents:
                if ent.label_ in ["PERSON", "ORG", "GPE", "LOC", "WORK_OF_ART", "EVENT", "PRODUCT", "LAW"]:
                    entities.append((ent.text.strip(), ent.label_))
        else:
            # Fallback keyword extraction if spacy is not available yet
            words = [w.strip() for w in text.split() if len(w.strip()) > 5 and w.strip()[0].isupper()]
            for w in words[:5]:
                entities.append((w, "CONCEPT"))
        return entities

    def get_graph_data(self, limit: int = 150) -> Dict[str, Any]:
        """
        Returns nodes and edges formatted for frontend visualization.
        """
        nodes = []
        edges = []
        
        # Sort nodes by degree so we return the most connected entities if graph is huge
        sorted_nodes = sorted(self.graph.degree, key=lambda x: x[1], reverse=True)[:limit]
        included_node_ids = set(n for n, _ in sorted_nodes)
        
        for node_id in included_node_ids:
            data = self.graph.nodes[node_id]
            nodes.append({
                "id": node_id,
                "label": data.get("label", node_id),
                "type": data.get("type", "entity"),
                "category": data.get("category", "Entity"),
                "degree": self.graph.degree(node_id)
            })

        for u, v, data in self.graph.edges(data=True):
            if u in included_node_ids and v in included_node_ids:
                edges.append({
                    "source": u,
                    "target": v,
                    "relation": data.get("relation", "linked"),
                    "weight": data.get("weight", 1)
                })

        return {"nodes": nodes, "edges": edges}

    def query_subgraph(self, query: str, max_depth: int = 1) -> Dict[str, Any]:
        """
        Returns a relevant subgraph centered around a query keyword.
        """
        query_lower = query.lower().strip()
        query_words = [w.lower() for w in query.split() if len(w) >= 3]
        matched_nodes = []
        for n in self.graph.nodes:
            label = str(self.graph.nodes[n].get("label", n)).lower()
            if query_lower in str(n) or query_lower in label or any(w in str(n) or w in label for w in query_words):
                matched_nodes.append(n)
        
        if not matched_nodes:
            return {"nodes": [], "edges": [], "summary": "No matching entities found in Knowledge Graph."}
        
        subgraph_nodes = set(matched_nodes)
        for node in matched_nodes:
            neighbors = list(self.graph.neighbors(node))
            subgraph_nodes.update(neighbors[:10])
            
        sub = self.graph.subgraph(subgraph_nodes)
        nodes = []
        edges = []
        for n in sub.nodes:
            data = sub.nodes[n]
            nodes.append({
                "id": n,
                "label": data.get("label", n),
                "type": data.get("type", "entity"),
                "category": data.get("category", "Entity")
            })
        for u, v, data in sub.edges(data=True):
            edges.append({
                "source": u,
                "target": v,
                "relation": data.get("relation", "linked"),
                "weight": data.get("weight", 1)
            })
            
        summary = f"Found {len(nodes)} interconnected entities/documents matching '{query}'."
        return {"nodes": nodes, "edges": edges, "summary": summary}
