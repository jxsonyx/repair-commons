extern crate std;

use crate::{Error, Outcome, Registry, RegistryClient};
use soroban_sdk::{testutils::Address as _, Address, BytesN, Env};

#[test]
fn rejects_unsigned_publish() {
    let env = Env::default();
    let operator = Address::generate(&env);
    let client = RegistryClient::new(&env, &env.register(Registry, (&operator,)));
    let publisher = Address::generate(&env);
    client.mock_all_auths().set_issuer(&publisher, &true);
    env.set_auths(&[]);
    let digest = BytesN::from_array(&env, &[1; 32]);
    assert!(client.try_publish(&publisher, &digest).is_err());
    assert!(client.report(&digest).is_none());
}

#[test]
fn lifecycle_preserves_dissent_after_withdrawal() {
    let env = Env::default();
    env.mock_all_auths();
    let operator = Address::generate(&env);
    let client = RegistryClient::new(&env, &env.register(Registry, (&operator,)));
    let publisher = Address::generate(&env);
    let witness = Address::generate(&env);
    let newcomer = Address::generate(&env);
    let digest = BytesN::from_array(&env, &[1; 32]);
    let evidence = BytesN::from_array(&env, &[2; 32]);

    assert_eq!(client.try_publish(&publisher, &digest), Err(Ok(Error::UnknownIssuer)));
    client.set_issuer(&publisher, &true);
    client.set_issuer(&witness, &true);
    client.set_issuer(&newcomer, &true);
    assert_eq!(client.try_attest(&witness, &digest, &Outcome::Refuted, &evidence),
        Err(Ok(Error::UnknownReport)));
    let empty = BytesN::from_array(&env, &[0; 32]);
    assert_eq!(client.try_publish(&publisher, &empty), Err(Ok(Error::EmptyDigest)));
    client.publish(&publisher, &digest);
    assert_eq!(client.try_publish(&publisher, &digest), Err(Ok(Error::DuplicateReport)));
    assert_eq!(client.try_attest(&publisher, &digest, &Outcome::Reproduced, &evidence),
        Err(Ok(Error::SelfAttestation)));
    client.attest(&witness, &digest, &Outcome::Refuted, &evidence);
    assert_eq!(client.try_attest(&witness, &digest, &Outcome::Reproduced, &evidence),
        Err(Ok(Error::DuplicateAttestation)));
    client.set_issuer(&publisher, &false);
    client.withdraw(&digest);
    assert!(client.report(&digest).unwrap().withdrawn);
    assert_eq!(client.attestation(&digest, &witness).unwrap().outcome, Outcome::Refuted);
    assert_eq!(client.try_attest(&newcomer, &digest, &Outcome::Reproduced, &evidence),
        Err(Ok(Error::Withdrawn)));
}
