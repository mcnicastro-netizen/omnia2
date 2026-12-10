/**
 * GTM-06C — smoke wiring: helper + payload shape used by StagingStudio.
 * Full RTL mount omitted (no @testing-library in package.json); logic covered here + unit suite.
 */
import {
  analyzeCreditSources,
  attachCreditSource,
  formatApiCreditError,
} from "../apps/immoweb/components/stagingCreditSource";

describe("GTM-06C StagingStudio credit_source wiring", () => {
  test("generate payload includes credit_source=organization when chosen", () => {
    const credits = {
      required: 1,
      spendable: 10,
      user_spendable: 10,
      balance: 10,
      ok: true,
    };
    expect(analyzeCreditSources(credits).needsExplicitChoice).toBe(true);
    const attached = attachCreditSource(
      {
        image_url: "https://example.com/a.jpg",
        room_type: "living",
        mode: "standard",
        num_variants: 1,
      },
      credits,
      "organization"
    );
    expect(attached.ok).toBe(true);
    expect(attached.payload.credit_source).toBe("organization");
    expect(attached.payload.image_url).toBe("https://example.com/a.jpg");
  });

  test("generate payload includes credit_source=user when chosen", () => {
    const credits = {
      required: 1,
      spendable: 10,
      user_spendable: 10,
      balance: 10,
      ok: true,
    };
    const attached = attachCreditSource({ image_url: "x" }, credits, "user");
    expect(attached.payload.credit_source).toBe("user");
  });

  test("blocked generate when ambiguous and no choice — no credit_source invented", () => {
    const credits = {
      required: 1,
      spendable: 5,
      user_spendable: 5,
      ok: true,
    };
    const attached = attachCreditSource({ image_url: "x" }, credits, "");
    expect(attached.ok).toBe(false);
    expect(attached.payload).toBeNull();
  });

  test("single-source org path still sends organization", () => {
    const credits = {
      required: 1,
      spendable: 5,
      user_spendable: 0,
      ok: true,
    };
    const attached = attachCreditSource({ image_url: "x" }, credits, "");
    expect(attached.ok).toBe(true);
    expect(attached.payload.credit_source).toBe("organization");
  });

  test("402 credit_source_required from API is human-readable", () => {
    expect(
      formatApiCreditError({
        error: "credit_source_required",
        message: "Specifica credit_source=organization oppure credit_source=user.",
      })
    ).toMatch(/credit_source|fonte|filiale|personale/i);
  });

  test("402 insufficient_credits on selected source does not suggest other pool", () => {
    const msg = formatApiCreditError({
      error: "insufficient_credits",
      message: "Crediti personali insufficienti: servono 2, saldo personale 0.",
      credit_source: "user",
    });
    expect(msg).toMatch(/personali/i);
    expect(msg.toLowerCase()).not.toMatch(/userò automaticamente|fallback|filiale al posto/);
  });
});
