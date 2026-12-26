use crate::json::Json;
use crate::types::Action;

pub fn action_to_json(a: Action) -> Json {
    match a {
        Action::TakeDistinct(mask) => Json::obj(vec![
            ("type", Json::Str("take_distinct".into())),
            ("mask", Json::Num(mask as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::TakeTwo(color) => Json::obj(vec![
            ("type", Json::Str("take_two".into())),
            ("color", Json::Num(color as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::ReserveVisible(slot) => Json::obj(vec![
            ("type", Json::Str("reserve_visible".into())),
            ("slot", Json::Num(slot as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::ReserveDeck(deck) => Json::obj(vec![
            ("type", Json::Str("reserve_deck".into())),
            ("deck", Json::Num(deck as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::BuyVisible { slot, double_golds } => Json::obj(vec![
            ("type", Json::Str("buy_visible".into())),
            ("slot", Json::Num(slot as f64)),
            ("double_golds", Json::Num(double_golds as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::BuyReserved { idx, double_golds } => Json::obj(vec![
            ("type", Json::Str("buy_reserved".into())),
            ("idx", Json::Num(idx as f64)),
            ("double_golds", Json::Num(double_golds as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::TakeBonusGem(color) => Json::obj(vec![
            ("type", Json::Str("take_bonus_gem".into())),
            ("color", Json::Num(color as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::SkipBonusGem => Json::obj(vec![
            ("type", Json::Str("skip_bonus_gem".into())),
            ("label", Json::Str(a.describe())),
        ]),
        Action::PairSatchel(color) => Json::obj(vec![
            ("type", Json::Str("pair_satchel".into())),
            ("color", Json::Num(color as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::CascadeTake(slot) => Json::obj(vec![
            ("type", Json::Str("cascade_take".into())),
            ("slot", Json::Num(slot as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::ReserveNoble(idx) => Json::obj(vec![
            ("type", Json::Str("reserve_noble".into())),
            ("idx", Json::Num(idx as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::PlaceStronghold(slot) => Json::obj(vec![
            ("type", Json::Str("place_stronghold".into())),
            ("slot", Json::Num(slot as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::MoveStronghold { from, to } => Json::obj(vec![
            ("type", Json::Str("move_stronghold".into())),
            ("from", Json::Num(from as f64)),
            ("to", Json::Num(to as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::RemoveStronghold(slot) => Json::obj(vec![
            ("type", Json::Str("remove_stronghold".into())),
            ("slot", Json::Num(slot as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::PassStronghold => Json::obj(vec![
            ("type", Json::Str("pass_stronghold".into())),
            ("label", Json::Str(a.describe())),
        ]),
        Action::ConquestBuy { slot, double_golds } => Json::obj(vec![
            ("type", Json::Str("conquest_buy".into())),
            ("slot", Json::Num(slot as f64)),
            ("double_golds", Json::Num(double_golds as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::SkipConquest => Json::obj(vec![
            ("type", Json::Str("skip_conquest".into())),
            ("label", Json::Str(a.describe())),
        ]),
        Action::DiscardToken(token) => Json::obj(vec![
            ("type", Json::Str("discard_token".into())),
            ("token", Json::Num(token as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::ClaimNoble(idx) => Json::obj(vec![
            ("type", Json::Str("claim_noble".into())),
            ("idx", Json::Num(idx as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::ClaimCity(idx) => Json::obj(vec![
            ("type", Json::Str("claim_city".into())),
            ("idx", Json::Num(idx as f64)),
            ("label", Json::Str(a.describe())),
        ]),
        Action::Pass => Json::obj(vec![
            ("type", Json::Str("pass".into())),
            ("label", Json::Str(a.describe())),
        ]),
    }
}

pub fn action_from_json(j: &Json) -> Result<Action, String> {
    let kind = j
        .get("type")
        .and_then(|v| v.as_str())
        .ok_or("Missing action.type")?;
    match kind {
        "take_distinct" => Ok(Action::TakeDistinct(
            j.get("mask").and_then(|v| v.as_u8()).ok_or("Missing mask")?,
        )),
        "take_two" => Ok(Action::TakeTwo(
            j.get("color").and_then(|v| v.as_u8()).ok_or("Missing color")?,
        )),
        "reserve_visible" => Ok(Action::ReserveVisible(
            j.get("slot").and_then(|v| v.as_u8()).ok_or("Missing slot")?,
        )),
        "reserve_deck" => Ok(Action::ReserveDeck(
            j.get("deck").and_then(|v| v.as_u8()).ok_or("Missing deck")?,
        )),
        "buy_visible" => Ok(Action::BuyVisible {
            slot: j.get("slot").and_then(|v| v.as_u8()).ok_or("Missing slot")?,
            double_golds: j.get("double_golds").and_then(|v| v.as_u8()).unwrap_or(0),
        }),
        "buy_reserved" => Ok(Action::BuyReserved {
            idx: j.get("idx").and_then(|v| v.as_u8()).ok_or("Missing idx")?,
            double_golds: j.get("double_golds").and_then(|v| v.as_u8()).unwrap_or(0),
        }),
        "take_bonus_gem" => Ok(Action::TakeBonusGem(
            j.get("color").and_then(|v| v.as_u8()).ok_or("Missing color")?,
        )),
        "skip_bonus_gem" => Ok(Action::SkipBonusGem),
        "pair_satchel" => Ok(Action::PairSatchel(
            j.get("color").and_then(|v| v.as_u8()).ok_or("Missing color")?,
        )),
        "cascade_take" => Ok(Action::CascadeTake(
            j.get("slot").and_then(|v| v.as_u8()).ok_or("Missing slot")?,
        )),
        "reserve_noble" => Ok(Action::ReserveNoble(
            j.get("idx").and_then(|v| v.as_u8()).ok_or("Missing idx")?,
        )),
        "place_stronghold" => Ok(Action::PlaceStronghold(
            j.get("slot").and_then(|v| v.as_u8()).ok_or("Missing slot")?,
        )),
        "move_stronghold" => Ok(Action::MoveStronghold {
            from: j.get("from").and_then(|v| v.as_u8()).ok_or("Missing from")?,
            to: j.get("to").and_then(|v| v.as_u8()).ok_or("Missing to")?,
        }),
        "remove_stronghold" => Ok(Action::RemoveStronghold(
            j.get("slot").and_then(|v| v.as_u8()).ok_or("Missing slot")?,
        )),
        "pass_stronghold" => Ok(Action::PassStronghold),
        "conquest_buy" => Ok(Action::ConquestBuy {
            slot: j.get("slot").and_then(|v| v.as_u8()).ok_or("Missing slot")?,
            double_golds: j.get("double_golds").and_then(|v| v.as_u8()).unwrap_or(0),
        }),
        "skip_conquest" => Ok(Action::SkipConquest),
        "discard_token" => Ok(Action::DiscardToken(
            j.get("token").and_then(|v| v.as_u8()).ok_or("Missing token")?,
        )),
        "claim_noble" => Ok(Action::ClaimNoble(
            j.get("idx").and_then(|v| v.as_u8()).ok_or("Missing idx")?,
        )),
        "claim_city" => Ok(Action::ClaimCity(
            j.get("idx").and_then(|v| v.as_u8()).ok_or("Missing idx")?,
        )),
        "pass" => Ok(Action::Pass),
        other => Err(format!("Unknown action type '{}'", other)),
    }
}
