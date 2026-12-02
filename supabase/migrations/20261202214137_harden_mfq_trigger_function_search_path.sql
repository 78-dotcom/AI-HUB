-- Pin the search_path of all archive trigger functions.
ALTER FUNCTION mfq.reject_mutation() SET search_path = '';
ALTER FUNCTION mfq.validate_prediction_insert() SET search_path = '';
ALTER FUNCTION mfq.validate_odds_insert() SET search_path = '';
ALTER FUNCTION mfq.validate_settlement_insert() SET search_path = '';
