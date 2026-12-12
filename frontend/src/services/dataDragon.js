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
