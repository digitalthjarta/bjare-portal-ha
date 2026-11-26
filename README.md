# Bjäre Fiber Säsong för Home Assistant

Styr hög hastighet (100/100 Mbit/s) på Bjäre Krafts **Fibersurf Säsong** från Home Assistant,
och därmed från Apple Home, automationer eller var du än är.

Bjäre Krafts portal (portal.bjarekraft.se) har ingen inloggning. Den känner igen anslutningen på
IP-adressen och fungerar därför bara inifrån huset. Den här integrationen körs på Home Assistant i
huset, så anropen kommer från rätt adress, och du kan styra hastigheten på distans via HA eller
HomeKit.

*Inofficiell integration, inte gjord av eller kopplad till Bjäre Kraft.*

## Krav

- Fibersurf Säsong 100/100 från Bjäre Kraft.
- Home Assistant 2024.12 eller senare, installerat **i huset** och ute på internet via Bjäre-fibern
  (inte via VPN eller mobilnät).

## Installation via HACS

1. Öppna **HACS** i Home Assistant.
2. Klicka på **⋮** uppe till höger och välj **Custom repositories**.
3. Klistra in `https://github.com/digitalthjarta/bjare-portal-ha`, välj typ **Integration** och
   klicka **Add**.
4. Sök efter **Bjäre Fiber Säsong** i HACS, öppna den och klicka **Download**.
5. Starta om Home Assistant (**Inställningar → System → ⏻ → Starta om**).
6. Gå till **Inställningar → Enheter och tjänster → Lägg till integration** och sök efter
   **Bjäre Fiber Säsong**. Integrationen hittar din adress själv; bekräfta att den stämmer.

Uppdateringar dyker sedan upp i HACS som vanligt.

### Manuell installation

Kopiera mappen `custom_components/bjare_fiber` till `/config/custom_components/` i Home Assistant
(till exempel med tilläggen *Samba share* eller *File editor*), starta om och lägg till
integrationen enligt steg 6 ovan.

## Vad du får

| Entitet | Beskrivning |
|---|---|
| Brytare **Hög hastighet** | På = aktivera 100/100, Av = tillbaka till 5/5 direkt. |
| Datum **Hög hastighet t.o.m.** | När den är på: flyttar slutdatumet. När den är av: slutdatum för nästa påslag. |
| Sensor **Dagar kvar** | Antal dagar med hög hastighet kvar på abonnemanget. |
| Sensor **Avaktiveras** | Datumet då portalen själv slår av hög hastighet. |

När brytaren slås på utan valt datum (till exempel från Apple Home) blir slutdatumet idag plus
**30 dagar**. Det ändrar du under **Enheter och tjänster → Bjäre Fiber Säsong → Konfigurera**.
Slutdatumet begränsas alltid till antalet dagar som finns kvar.

Status hämtas från portalen var tionde minut och direkt efter varje ändring.

## Apple Home

Om du använder **HomeKit Bridge** i Home Assistant: se till att brytaren *Hög hastighet* ingår i
bryggans filter (Inställningar → Enheter och tjänster → HomeKit Bridge → Konfigurera). Den visas
då som en vanlig brytare i Hem-appen. Datum och sensorer stöds inte av HomeKit men syns i HA.

Vill du att den slås av automatiskt kan du skapa en automation, i Hem-appen eller i HA.
Exempel i HA som stänger av klockan 11 dagen efter att den slagits på när någon checkar ut:

```yaml
automation:
  - alias: "Bjäre: stäng av hög hastighet kl 11"
    triggers:
      - trigger: time
        at: "11:00:00"
    conditions:
      - condition: state
        entity_id: input_boolean.utcheckning_idag   # din egen hjälpare eller kalendervillkor
        state: "on"
    actions:
      - action: switch.turn_off
        target:
          entity_id: switch.bjare_fiber_hog_hastighet
```

Kontrollera det faktiska entitets-ID:t under **Enheter och tjänster → Entiteter**.

## Felsökning

- **"Portalen kunde inte identifiera anslutningen"**: Home Assistant går inte ut via Bjäre-fibern.
  Kontrollera VPN, reservuppkoppling eller om HA sitter på ett annat nät.
- Entiteterna blir *otillgängliga* om portalen inte svarar; de kommer tillbaka av sig själva.

## Så fungerar det

Integrationen använder samma två anrop som portalens webbsida:

- `GET /api/portal/1.0/access/` – status, slutdatum och dagar kvar.
- `POST /api/portal/1.0/prepaid/` med `{"action": "activate" | "deactivate" | "update", "endDate": "ÅÅÅÅ-MM-DD"}`.

## Licens

MIT
