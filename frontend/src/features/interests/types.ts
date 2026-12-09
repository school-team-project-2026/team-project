export type InterestItem = {
    id:number;
    name: string;
    category: string;
    comment: string | null;
    created_at: string;
};

export type InterestItemCreate = {
    name: string;
    category: string;
    comment?: string | null;
};

export type InterestItemUpdate = {
    name?: string;
    category?: string;
    comment?: string | null;
};