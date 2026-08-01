"""Programmatic usage examples for the OSINT Persona Research Console.

Run:
    python examples.py

Shows the public API of every module without the interactive console.
The terminology follows the workbench: you MINE identities instead of
generating them, and TRACE families/communities instead of building them.
"""

from __future__ import annotations

from modules import CryptoManager, Exporter, IdentityGenerator, MLPredictor, SynthWorld


def demo_generator() -> None:
    """IdentityGenerator: mined identities, Luhn cards and national IDs."""
    gen = IdentityGenerator()

    # A single identity in ES
    identity = gen.generate("ES")
    print("1) Identity ES:")
    print(f"   {identity['personal']['full_name']} | "
          f"{identity['personal']['national_id']} | "
          f"{identity['contact']['email']}")
    print(f"   IP: {identity['digital']['ipv4']} "
          f"({identity['digital']['isp']}) | "
          f"City: {identity['contact']['city']}")
    print(f"   Family: father={identity['family']['father']}, "
          f"children={len(identity['family']['children'])}")
    print(f"   Assets: {len(identity['assets']['properties'])} properties, "
          f"{len(identity['assets']['vehicles'])} vehicles")

    # Batch of 5 in Colombia
    batch = gen.generate_batch(5, "CO")
    print(f"2) CO batch: {len(batch)} identities")

    # Luhn-valid card
    card = gen.generate_card("VISA")
    print(f"3) Card {card['type']}: {card['formatted']} "
          f"-> Luhn valid: {gen.is_valid_luhn(card['number'])}")


def demo_synthworld() -> None:
    """SynthWorld: families, communities and connection exports."""
    gen = IdentityGenerator()
    sw = SynthWorld(gen)

    family = sw.create_family("MX", size=5)
    community = sw.create_community("PE", families=3, members_per_family=4)

    print("1) Family:", family["name"],
          f"({family['size']} members, {len(family['connections'])} edges)")
    print("2) Community:", community["total_members"], "members,",
          len(community["connections"]), "inter-family links")

    path = sw.export_connections(community, "exports/community_example.json")
    print("3) Connections exported:", path)


def demo_crypto() -> None:
    """CryptoManager: encryption, decryption and masking."""
    crypto = CryptoManager()
    gen = IdentityGenerator()
    identity = gen.generate("ES")

    token = crypto.encrypt_str("research-passphrase")
    print("1) encrypt_str/decrypt_str:", crypto.decrypt_str(token))

    masked = crypto.mask_sensitive_data(identity)
    print("2) Masked card:", masked["financial"]["number"])
    print("   Masked IP:", masked["digital"]["ipv4"])
    print("   Masked email:", masked["contact"]["email"])


def demo_ml() -> None:
    """MLPredictor: training with cross-validation and prediction."""
    ml = MLPredictor()
    ml.generate_training_data(500)
    acc = ml.train()
    print(f"1) Test accuracy: {acc:.2%} "
          f"(CV: {[f'{s:.2%}' for s in ml.cv_scores]})")

    gen = IdentityGenerator()
    identity = gen.generate("CO")
    result = ml.predict_from_identity(identity)
    print(f"2) Real country {identity['personal']['country_code']} -> "
          f"predicted {result['predicted_country']} "
          f"({result['confidence']:.2%})")

    ml.save_model()
    print("3) Model persisted in data/models/")


def demo_exporter() -> None:
    """Exporter: export to JSON, CSV, SQLite, Excel and PDF."""
    gen = IdentityGenerator()
    data = gen.generate_batch(3, "MX")
    ex = Exporter()

    for fmt in ("json", "csv", "sqlite", "excel", "pdf"):
        filepath = getattr(ex, f"to_{fmt}")(data)
        print(f"1) Exported {fmt.upper()}: {filepath}")

    report = ex.generate_report(data)
    print(f"2) Report: {report['total_identities']} identities, "
          f"avg age {report['average_age']}")


if __name__ == "__main__":
    print("=" * 64)
    print("  OSINT Persona Research Console - Examples")
    print("=" * 64)

    print("\n--- GENERATOR ---")
    demo_generator()
    print("\n--- SYNTHWORLD ---")
    demo_synthworld()
    print("\n--- CRYPTO ---")
    demo_crypto()
    print("\n--- ML PREDICTOR ---")
    demo_ml()
    print("\n--- EXPORTER ---")
    demo_exporter()
    print("\nExamples completed.")
