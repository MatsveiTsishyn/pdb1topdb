
# Imports ----------------------------------------------------------------------
from typing import Optional


# Main -------------------------------------------------------------------------
class BioUnitChainsMapping:
    """Mapping from chains ids in a BioUnit 3D Structure ('.pdb1') to a normal 3D structure ('.pdb')
    * Maps (model_id, chain_id) pairs to unique characters from a customizable chains_alphabet.
    * Preserves existing chain_id as the mapped character if it exists in the chains_alphabet.
    """
    
    # Constants ----------------------------------------------------------------
    DEFAULT_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    FORBIDDEN_CHARACTERS = " "
    
    # Constructor --------------------------------------------------------------
    def __init__(
            self,
            biounit_chains_ids: list[tuple[int, str]],
            chains_alphabet: Optional[str] = None,
        ):
        """
        Args:
            biounit_chains_ids: List of (model_id, chain_id) pairs to map.
            chains_alphabet: Custom chains_alphabet for mapping. If None, uses DEFAULT_ALPHABET.
        """

        # Init
        self.chains_alphabet = chains_alphabet
        if self.chains_alphabet is None:
            self.chains_alphabet = str(self.DEFAULT_ALPHABET) # copy string
        else:
            if not isinstance(self.chains_alphabet, str):
                raise TypeError(f"Input chains_alphabet must be a string (not a {type(self.chains_alphabet)}).")
            if len(set(self.chains_alphabet)) != len(self.chains_alphabet):
                raise ValueError(
                    f"Input chains_alphabet='{self.chains_alphabet}' can not contain redundencies."
                )
            for char in self.FORBIDDEN_CHARACTERS:
                if char in self.chains_alphabet:
                    raise ValueError(f"Input chains_alphabet='{self.chains_alphabet}' can not contain forbidden character '{char}'.")
        if len(biounit_chains_ids) > len(self.chains_alphabet):
            raise ValueError(
                f"Too much different (model_id + chain_id) pairs in the BioUnit (L={len(biounit_chains_ids)}) "
                f"to map into available chains_alphabet (L={len(self.chains_alphabet)}). \n"
                f" * chains_alphabet: '{self.chains_alphabet}'"
            )
        if len(set(biounit_chains_ids)) != len(biounit_chains_ids):
            raise ValueError(
                f"Input biounit_chains_ids can not contain redundencies "
                f"(L: {len(biounit_chains_ids)} -> {len(set(biounit_chains_ids))})."
            )
        for (model_id, chain_id) in biounit_chains_ids:
            for char in self.FORBIDDEN_CHARACTERS:
                if char == chain_id:
                    raise ValueError(
                        f"Input biounit_chain_id='{(model_id, chain_id)}' "
                        f"can not contain forbidden character '{char}' as chain descriptor."
                    )
        available_chars = list(self.chains_alphabet)[::-1] # to use pop() for queue behavior
        self.mapping: dict[tuple[int, str], str] = {}

        # Set models and chain_names
        self.models: list[int] = []
        self.chains: list[str] = []
        for model_id, chain_id in biounit_chains_ids:
            if model_id not in self.models:
                self.models.append(model_id)
            if chain_id not in self.chains:
                self.chains.append(chain_id)

        # First loop to map existing chain_ids like (1, "B") -> "B"
        for biounit_chain_id in biounit_chains_ids:
            model_id, chain_id = biounit_chain_id
            if chain_id in available_chars:
                self.mapping[biounit_chain_id] = chain_id
                available_chars.remove(chain_id)

        # Second loop to map remaining ids
        for biounit_chain_id in biounit_chains_ids:
            if biounit_chain_id in self.mapping:
                continue
            new_chain_id = available_chars.pop()
            self.mapping[biounit_chain_id] = new_chain_id

        # Re-order mapping (to preserve initial input order)
        self.mapping = {
            biounit_chain_id: self.mapping[biounit_chain_id]
            for biounit_chain_id in biounit_chains_ids
        }

        # Create model_mapping
        self.mapping_by_model: dict[int, dict[str, str]] = {}
        for (model_id, chain_id), chain_id_new in self.mapping.items():
            if model_id not in self.mapping_by_model:
                self.mapping_by_model[model_id] = {}
            self.mapping_by_model[model_id][chain_id] = chain_id_new


    # Methods ------------------------------------------------------------------
    def get(self, biounit_chain_id: tuple[int, str]) -> str:
        """Map BioUnit chain_id (model_id: int, chain_id: str) to PDB chain_id.
        - such as (1, 'A') -> 'A' and (2, 'A') -> 'B'
        """
        return self.mapping.get(biounit_chain_id)


