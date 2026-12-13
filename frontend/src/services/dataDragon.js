const PATCH_VERSION = "15.14.1";

const BASE_URL =
  `https://ddragon.leagueoflegends.com/cdn/${PATCH_VERSION}`;

export async function getChampions() {
  const response = await fetch(
    `${BASE_URL}/data/en_US/champion.json`
  );

  if (!response.ok) {
    throw new Error("Failed to load champions");
  }

  const data = await response.json();

  return Object.values(data.data).map((champion) => ({
    id: Number(champion.key),
    name: champion.name,
    title: champion.title,
    tags: champion.tags,
    image: `${BASE_URL}/img/champion/${champion.image.full}`,
  }));
}

export async function getRunes() {
  const response = await fetch(
    `${BASE_URL}/data/en_US/runesReforged.json`
  );

  if (!response.ok) {
    throw new Error("Failed to load runes");
  }

  const data = await response.json();

  return data.map((rune) => ({
    id: rune.id,
    name: rune.name,
    image: `https://ddragon.leagueoflegends.com/cdn/img/${rune.icon}`
  }));
}

export async function getSummonerSpells() {
  const response = await fetch(
    `${BASE_URL}/data/en_US/summoner.json`
  );

  if (!response.ok) {
    throw new Error("Failed to load summoner spells");
  }

  const data = await response.json();

  return Object.values(data.data)
    .filter((spell) => spell.modes.includes("CLASSIC"))
    .map((spell) => ({
      id: Number(spell.key),
      name: spell.name,
      description: spell.description,
      image: `${BASE_URL}/img/spell/${spell.image.full}`
    }));
}
