#![no_std]

use soroban_sdk::{contract, contracterror, contractimpl, contracttype, Address, BytesN, Env};

#[contracttype]
#[derive(Clone)]
enum Key {
    Admin,
    Issuer(Address),
    Report(BytesN<32>),
    Attestation(BytesN<32>, Address),
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Report {
    pub publisher: Address,
    pub withdrawn: bool,
    pub created: u32,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Outcome {
    Reproduced,
    Refuted,
    Inconclusive,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Attestation {
    pub outcome: Outcome,
    pub evidence: BytesN<32>,
    pub created: u32,
}

#[contracterror]
#[derive(Copy, Clone, Debug, Eq, PartialEq)]
#[repr(u32)]
pub enum Error {
    UnknownIssuer = 1,
    DuplicateReport = 2,
    UnknownReport = 3,
    SelfAttestation = 4,
    DuplicateAttestation = 5,
    Withdrawn = 6,
    EmptyDigest = 7,
}

fn require_active(env: &Env, issuer: &Address) -> Result<(), Error> {
    issuer.require_auth();
    if env.storage().persistent().get::<_, bool>(&Key::Issuer(issuer.clone())) != Some(true) {
        return Err(Error::UnknownIssuer);
    }
    Ok(())
}

fn check_digest(env: &Env, digest: &BytesN<32>) -> Result<(), Error> {
    if digest == &BytesN::from_array(env, &[0; 32]) {
        return Err(Error::EmptyDigest);
    }
    Ok(())
}

#[contract]
pub struct Registry;

#[contractimpl]
impl Registry {
    pub fn __constructor(env: Env, admin: Address) {
        env.storage().instance().set(&Key::Admin, &admin);
    }

    pub fn set_issuer(env: Env, issuer: Address, active: bool) {
        let admin: Address = env.storage().instance().get(&Key::Admin).unwrap();
        admin.require_auth();
        env.storage().persistent().set(&Key::Issuer(issuer), &active);
    }

    pub fn publish(env: Env, publisher: Address, digest: BytesN<32>) -> Result<(), Error> {
        require_active(&env, &publisher)?;
        check_digest(&env, &digest)?;
        let key = Key::Report(digest);
        let store = env.storage().persistent();
        if store.has(&key) {
            return Err(Error::DuplicateReport);
        }
        store.set(&key, &Report { publisher, withdrawn: false, created: env.ledger().sequence() });
        Ok(())
    }

    pub fn report(env: Env, digest: BytesN<32>) -> Option<Report> {
        env.storage().persistent().get(&Key::Report(digest))
    }

    pub fn attest(
        env: Env,
        issuer: Address,
        digest: BytesN<32>,
        outcome: Outcome,
        evidence: BytesN<32>,
    ) -> Result<(), Error> {
        require_active(&env, &issuer)?;
        check_digest(&env, &evidence)?;
        let report = Self::report(env.clone(), digest.clone()).ok_or(Error::UnknownReport)?;
        if report.withdrawn {
            return Err(Error::Withdrawn);
        }
        if report.publisher == issuer {
            return Err(Error::SelfAttestation);
        }
        let key = Key::Attestation(digest, issuer);
        let store = env.storage().persistent();
        if store.has(&key) {
            return Err(Error::DuplicateAttestation);
        }
        store.set(&key, &Attestation { outcome, evidence, created: env.ledger().sequence() });
        Ok(())
    }

    pub fn attestation(env: Env, digest: BytesN<32>, issuer: Address) -> Option<Attestation> {
        env.storage().persistent().get(&Key::Attestation(digest, issuer))
    }

    pub fn withdraw(env: Env, digest: BytesN<32>) -> Result<(), Error> {
        let mut report = Self::report(env.clone(), digest.clone()).ok_or(Error::UnknownReport)?;
        report.publisher.require_auth();
        if report.withdrawn {
            return Err(Error::Withdrawn);
        }
        report.withdrawn = true;
        env.storage().persistent().set(&Key::Report(digest), &report);
        Ok(())
    }
}

#[cfg(test)]
mod tests;
