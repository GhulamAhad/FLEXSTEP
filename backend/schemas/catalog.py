from pydantic import BaseModel, Field, computed_field, model_validator

class CategoryIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    image_url: str | None = None

class CategoryOut(CategoryIn):
    id: int
    slug: str
    model_config = {"from_attributes": True}

class BrandIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    logo_url: str | None = None
    description: str | None = None

class BrandOut(BrandIn):
    id: int
    model_config = {"from_attributes": True}

class SizeIn(BaseModel):
    size: str = Field(min_length=1, max_length=10)
    stock: int = Field(ge=0)

class ColorIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    hex_code: str | None = Field(default=None, max_length=9)

class SizeOut(SizeIn):
    model_config = {"from_attributes": True}

class ColorOut(ColorIn):
    model_config = {"from_attributes": True}

class ImageOut(BaseModel):
    id: int
    url: str
    is_primary: bool
    model_config = {"from_attributes": True}

class ProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str | None = None
    price: float = Field(gt=0)
    discount_price: float | None = Field(default=None, gt=0)
    category_id: int
    brand_id: int | None = None
    is_active: bool = True
    is_featured: bool = False
    sizes: list[SizeIn] = []
    colors: list[ColorIn] = []

    @model_validator(mode="after")
    def check_discount(self):
        if self.discount_price is not None and self.discount_price >= self.price:
            raise ValueError("discount_price must be lower than price")
        if len({s.size for s in self.sizes}) != len(self.sizes):
            raise ValueError("Duplicate sizes")
        return self

class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    price: float | None = Field(default=None, gt=0)
    discount_price: float | None = Field(default=None, gt=0)
    category_id: int | None = None
    brand_id: int | None = None
    is_active: bool | None = None
    is_featured: bool | None = None
    sizes: list[SizeIn] | None = None   # if sent, replaces all sizes/stock
    colors: list[ColorIn] | None = None

class ProductOut(BaseModel):
    id: int
    name: str
    slug: str
    description: str | None
    price: float
    discount_price: float | None
    category_id: int
    brand_id: int | None
    is_active: bool
    is_featured: bool
    images: list[ImageOut]
    sizes: list[SizeOut]
    colors: list[ColorOut]
    model_config = {"from_attributes": True}

    @computed_field
    @property
    def final_price(self) -> float:
        return self.discount_price if self.discount_price else self.price

    @computed_field
    @property
    def in_stock(self) -> bool:
        return any(s.stock > 0 for s in self.sizes)

class ProductPage(BaseModel):
    items: list[ProductOut]
    total: int
    page: int
    pages: int
