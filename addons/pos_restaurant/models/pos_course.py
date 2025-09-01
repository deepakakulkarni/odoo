from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PosCourse(models.Model):
    _name = 'pos.course'
    _description = 'POS Course'
    _inherit = ['pos.load.mixin']
    _order = 'sequence'

    def _default_sequence(self):
        return (self.search([], order="sequence desc", limit=1).sequence or 0) + 1

    name = fields.Char(string="Course Name", required=True)
    sequence = fields.Integer(string="Sequence", default=_default_sequence)
    category_ids = fields.Many2many('pos.category', string="Pos Category", required=True)

    _name_unique = models.Constraint(
        'unique (name)',
        'A course with this name already exists',
    )

    @api.constrains('category_ids')
    def _check_unique_category(self):
        for course in self:
            if not course.category_ids:
                continue

            duplicate_courses = self.search([
                ('id', '!=', course.id),
                ('category_ids', 'in', course.category_ids.ids),
            ], limit=1)

            if duplicate_courses:
                conflicting_categories = course.category_ids & duplicate_courses.category_ids

                raise ValidationError(_(
                    "Category '%(category)s' is already assigned to course '%(course)s'.",
                    category=", ".join(conflicting_categories.mapped("name")),
                    course=duplicate_courses.name,
                ))

    @api.model
    def _load_pos_data_domain(self, data, config):
        return []

    @api.model
    def _load_pos_data_fields(self, config):
        return ['name', 'sequence', 'category_ids']
